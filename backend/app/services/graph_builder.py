"""
Graph Building Service
Interface 2: Build Standalone Graph using Zep API
"""

import os
import uuid
import time
import threading
import logging
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass

from zep_cloud.client import Zep
from zep_cloud import EpisodeData, EntityEdgeSourceTarget

from ..config import Config
from ..models.task import TaskManager, TaskStatus
from ..utils.zep_paging import fetch_all_nodes, fetch_all_edges
from .text_processor import TextProcessor
from .live_news_fetcher import LiveDataFetcher
from .old_news_fetcher import GDELTHistoricalMonitor
from .evidence_scorer import (
    normalize_live_article,
    normalize_historical_article,
    summarize_signals,
    build_forecast_baseline,
    format_evidence_digest,
)
from ..utils.llm_client import LLMClient

logger = logging.getLogger('mirofish.graph_builder')


@dataclass
class GraphInfo:
    """Graph information"""
    graph_id: str
    node_count: int
    edge_count: int
    entity_types: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "graph_id": self.graph_id,
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "entity_types": self.entity_types,
        }


class GraphBuilderService:
    """
    Graph Building Service
    Responsible for calling Zep API to build knowledge graphs
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or Config.ZEP_API_KEY
        if not self.api_key:
            raise ValueError("ZEP_API_KEY is not configured")
        
        self.client = Zep(api_key=self.api_key)
        self.task_manager = TaskManager()
    
    def build_graph_async(
        self,
        text: str,
        ontology: Dict[str, Any],
        graph_name: str = "MiroFish Graph",
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        batch_size: int = 3
    ) -> str:
        """
        Build graph asynchronously
        
        Args:
            text: Input text
            ontology: Ontology definition (output from interface 1)
            graph_name: Graph name
            chunk_size: Text chunk size
            chunk_overlap: Chunk overlap size
            batch_size: Number of chunks per batch
            
        Returns:
            Task ID
        """
        # Create task
        task_id = self.task_manager.create_task(
            task_type="graph_build",
            metadata={
                "graph_name": graph_name,
                "chunk_size": chunk_size,
                "text_length": len(text),
            }
        )
        
        # Execute build in background thread
        thread = threading.Thread(
            target=self._build_graph_worker,
            args=(task_id, text, ontology, graph_name, chunk_size, chunk_overlap, batch_size)
        )
        thread.daemon = True
        thread.start()
        
        return task_id
    
    def _build_graph_worker(
        self,
        task_id: str,
        text: str,
        ontology: Dict[str, Any],
        graph_name: str,
        chunk_size: int,
        chunk_overlap: int,
        batch_size: int
    ):
        """Graph build worker thread"""
        try:
            self.task_manager.update_task(
                task_id,
                status=TaskStatus.PROCESSING,
                progress=5,
                message="Starting graph build..."
            )
            
            # 1. Create graph
            graph_id = self.create_graph(graph_name)
            self.task_manager.update_task(
                task_id,
                progress=10,
                message=f"Graph created: {graph_id}"
            )
            
            # 2. Set ontology
            self.set_ontology(graph_id, ontology)
            self.task_manager.update_task(
                task_id,
                progress=15,
                message="Ontology set"
            )
            
            # 3. Split text into chunks
            chunks = TextProcessor.split_text(text, chunk_size, chunk_overlap)
            total_chunks = len(chunks)
            self.task_manager.update_task(
                task_id,
                progress=20,
                message=f"Text split into {total_chunks} chunks"
            )
            
            # 4. Send data in batches
            episode_uuids = self.add_text_batches(
                graph_id, chunks, batch_size,
                lambda msg, prog: self.task_manager.update_task(
                    task_id,
                    progress=20 + int(prog * 0.4),  # 20-60%
                    message=msg
                )
            )
            
            # 5. Wait for Zep to finish processing
            self.task_manager.update_task(
                task_id,
                progress=60,
                message="Waiting for Zep to process data..."
            )
            
            self._wait_for_episodes(
                episode_uuids,
                lambda msg, prog: self.task_manager.update_task(
                    task_id,
                    progress=60 + int(prog * 0.3),  # 60-90%
                    message=msg
                )
            )
            
            # 6. Get graph information
            self.task_manager.update_task(
                task_id,
                progress=90,
                message="Fetching graph information..."
            )
            
            graph_info = self._get_graph_info(graph_id)
            
            # Complete
            self.task_manager.complete_task(task_id, {
                "graph_id": graph_id,
                "graph_info": graph_info.to_dict(),
                "chunks_processed": total_chunks,
            })
            
        except Exception as e:
            import traceback
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            self.task_manager.fail_task(task_id, error_msg)
    
    def create_graph(self, name: str) -> str:
        """Create Zep graph (public method)"""
        graph_id = f"mirofish_{uuid.uuid4().hex[:16]}"
        
        self.client.graph.create(
            graph_id=graph_id,
            name=name,
            description="MiroFish Prediction Graph"
        )
        
        return graph_id
    
    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]):
        """Set graph ontology (public method)"""
        import warnings
        from typing import Optional
        from pydantic import Field
        from zep_cloud.external_clients.ontology import EntityModel, EntityText, EdgeModel
        
        # Suppress Pydantic v2 warnings about Field(default=None)
        # This is required usage by Zep SDK, warnings come from dynamic class creation, safe to ignore
        warnings.filterwarnings('ignore', category=UserWarning, module='pydantic')
        
        # Zep reserved names, cannot be used as attribute names
        RESERVED_NAMES = {'uuid', 'name', 'group_id', 'name_embedding', 'summary', 'created_at'}
        
        def safe_attr_name(attr_name: str) -> str:
            """Convert reserved names to safe names"""
            if attr_name.lower() in RESERVED_NAMES:
                return f"entity_{attr_name}"
            return attr_name
        
        # Dynamically create entity types
        entity_types = {}
        for entity_def in ontology.get("entity_types", []):
            name = entity_def["name"]
            description = entity_def.get("description", f"A {name} entity.")
            
            # Create attribute dict and type annotations (required for Pydantic v2)
            attrs = {"__doc__": description}
            annotations = {}
            
            for attr_def in entity_def.get("attributes", []):
                attr_name = safe_attr_name(attr_def["name"])  # Use safe name
                attr_desc = attr_def.get("description", attr_name)
                # Zep API requires Field description, this is mandatory
                attrs[attr_name] = Field(description=attr_desc, default=None)
                annotations[attr_name] = Optional[EntityText]  # Type annotation
            
            attrs["__annotations__"] = annotations
            
            # Dynamically create class
            entity_class = type(name, (EntityModel,), attrs)
            entity_class.__doc__ = description
            entity_types[name] = entity_class
        
        # Dynamically create edge types
        edge_definitions = {}
        for edge_def in ontology.get("edge_types", []):
            name = edge_def["name"]
            description = edge_def.get("description", f"A {name} relationship.")
            
            # Create attribute dict and type annotations
            attrs = {"__doc__": description}
            annotations = {}
            
            for attr_def in edge_def.get("attributes", []):
                attr_name = safe_attr_name(attr_def["name"])  # Use safe name
                attr_desc = attr_def.get("description", attr_name)
                # Zep API requires Field description, this is mandatory
                attrs[attr_name] = Field(description=attr_desc, default=None)
                annotations[attr_name] = Optional[str]  # Edge attributes use str type
            
            attrs["__annotations__"] = annotations
            
            # Dynamically create class
            class_name = ''.join(word.capitalize() for word in name.split('_'))
            edge_class = type(class_name, (EdgeModel,), attrs)
            edge_class.__doc__ = description
            
            # Build source_targets
            source_targets = []
            for st in edge_def.get("source_targets", []):
                source_targets.append(
                    EntityEdgeSourceTarget(
                        source=st.get("source", "Entity"),
                        target=st.get("target", "Entity")
                    )
                )
            
            if source_targets:
                edge_definitions[name] = (edge_class, source_targets)
        
        # Call Zep API to set ontology
        if entity_types or edge_definitions:
            self.client.graph.set_ontology(
                graph_ids=[graph_id],
                entities=entity_types if entity_types else None,
                edges=edge_definitions if edge_definitions else None,
            )
    
    def add_text_batches(
        self,
        graph_id: str,
        chunks: List[str],
        batch_size: int = 3,
        progress_callback: Optional[Callable] = None
    ) -> List[str]:
        """Add text to graph in batches, return list of all episode uuids"""
        episode_uuids = []
        total_chunks = len(chunks)
        
        for i in range(0, total_chunks, batch_size):
            batch_chunks = chunks[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (total_chunks + batch_size - 1) // batch_size
            
            if progress_callback:
                progress = (i + len(batch_chunks)) / total_chunks
                progress_callback(
                    f"Sending batch {batch_num}/{total_batches} ({len(batch_chunks)} chunks)...",
                    progress
                )
            
            # Build episode data
            episodes = [
                EpisodeData(data=chunk, type="text")
                for chunk in batch_chunks
            ]
            
            # Send to Zep
            try:
                batch_result = self.client.graph.add_batch(
                    graph_id=graph_id,
                    episodes=episodes
                )
                
                # Collect returned episode uuids
                if batch_result and isinstance(batch_result, list):
                    for ep in batch_result:
                        ep_uuid = getattr(ep, 'uuid_', None) or getattr(ep, 'uuid', None)
                        if ep_uuid:
                            episode_uuids.append(ep_uuid)
                
                # Avoid requests being too fast
                time.sleep(1)
                
            except Exception as e:
                if progress_callback:
                    progress_callback(f"Batch {batch_num} send failed: {str(e)}", 0)
                raise
        
        return episode_uuids
    
    def _wait_for_episodes(
        self,
        episode_uuids: List[str],
        progress_callback: Optional[Callable] = None,
        timeout: int = 600
    ):
        """Wait for all episodes to finish processing (by querying each episode's processed status)"""
        if not episode_uuids:
            if progress_callback:
                progress_callback("Nothing to wait for (no episodes)", 1.0)
            return
        
        start_time = time.time()
        pending_episodes = set(episode_uuids)
        completed_count = 0
        total_episodes = len(episode_uuids)
        
        if progress_callback:
            progress_callback(f"Waiting for {total_episodes} chunks to be processed...", 0)
        
        while pending_episodes:
            if time.time() - start_time > timeout:
                if progress_callback:
                    progress_callback(
                        f"Some chunks timed out, completed {completed_count}/{total_episodes}",
                        completed_count / total_episodes
                    )
                break
            
            # Check processing status of each episode
            for ep_uuid in list(pending_episodes):
                try:
                    episode = self.client.graph.episode.get(uuid_=ep_uuid)
                    is_processed = getattr(episode, 'processed', False)
                    
                    if is_processed:
                        pending_episodes.remove(ep_uuid)
                        completed_count += 1
                        
                except Exception as e:
                    # Ignore individual query errors, continue
                    pass
            
            elapsed = int(time.time() - start_time)
            if progress_callback:
                progress_callback(
                    f"Zep processing... {completed_count}/{total_episodes} done, {len(pending_episodes)} pending ({elapsed}s)",
                    completed_count / total_episodes if total_episodes > 0 else 0
                )
            
            if pending_episodes:
                time.sleep(3)  # Check every 3 seconds
        
        if progress_callback:
            progress_callback(f"Processing complete: {completed_count}/{total_episodes}", 1.0)
    
    def _get_graph_info(self, graph_id: str) -> GraphInfo:
        """Get graph information"""
        # Get nodes (paginated)
        nodes = fetch_all_nodes(self.client, graph_id)

        # Get edges (paginated)
        edges = fetch_all_edges(self.client, graph_id)

        # Count entity types
        entity_types = set()
        for node in nodes:
            if node.labels:
                for label in node.labels:
                    if label not in ["Entity", "Node"]:
                        entity_types.add(label)

        return GraphInfo(
            graph_id=graph_id,
            node_count=len(nodes),
            edge_count=len(edges),
            entity_types=list(entity_types)
        )
    
    def get_graph_data(self, graph_id: str) -> Dict[str, Any]:
        """
        Get complete graph data (including detailed information)
        
        Args:
            graph_id: Graph ID
            
        Returns:
            Dictionary containing nodes and edges, including time info, attributes, and other details
        """
        nodes = fetch_all_nodes(self.client, graph_id)
        edges = fetch_all_edges(self.client, graph_id)

        # Create node map for getting node names
        node_map = {}
        for node in nodes:
            node_map[node.uuid_] = node.name or ""
        
        nodes_data = []
        for node in nodes:
            # Get creation time
            created_at = getattr(node, 'created_at', None)
            if created_at:
                created_at = str(created_at)
            
            nodes_data.append({
                "uuid": node.uuid_,
                "name": node.name,
                "labels": node.labels or [],
                "summary": node.summary or "",
                "attributes": node.attributes or {},
                "created_at": created_at,
            })
        
        edges_data = []
        for edge in edges:
            # Get time information
            created_at = getattr(edge, 'created_at', None)
            valid_at = getattr(edge, 'valid_at', None)
            invalid_at = getattr(edge, 'invalid_at', None)
            expired_at = getattr(edge, 'expired_at', None)
            
            # Get episodes
            episodes = getattr(edge, 'episodes', None) or getattr(edge, 'episode_ids', None)
            if episodes and not isinstance(episodes, list):
                episodes = [str(episodes)]
            elif episodes:
                episodes = [str(e) for e in episodes]
            
            # Get fact_type
            fact_type = getattr(edge, 'fact_type', None) or edge.name or ""
            
            edges_data.append({
                "uuid": edge.uuid_,
                "name": edge.name or "",
                "fact": edge.fact or "",
                "fact_type": fact_type,
                "source_node_uuid": edge.source_node_uuid,
                "target_node_uuid": edge.target_node_uuid,
                "source_node_name": node_map.get(edge.source_node_uuid, ""),
                "target_node_name": node_map.get(edge.target_node_uuid, ""),
                "attributes": edge.attributes or {},
                "created_at": str(created_at) if created_at else None,
                "valid_at": str(valid_at) if valid_at else None,
                "invalid_at": str(invalid_at) if invalid_at else None,
                "expired_at": str(expired_at) if expired_at else None,
                "episodes": episodes or [],
            })
        
        return {
            "graph_id": graph_id,
            "nodes": nodes_data,
            "edges": edges_data,
            "node_count": len(nodes_data),
            "edge_count": len(edges_data),
        }
    
    def delete_graph(self, graph_id: str):
        """Delete graph"""
        self.client.graph.delete(graph_id=graph_id)

    def _generate_smart_news_queries(
        self,
        query: str,
        context_text: Optional[str] = None,
        k: int = 3,
        country1: Optional[str] = None,
        country2: Optional[str] = None
    ) -> List[str]:
        """
        Use an LLM to generate k optimized NewsAPI search queries.
        """
        if not context_text and country1 and country2:
            base = f'("{country1}" AND "{country2}") AND (war OR conflict OR military OR border OR escalation OR strike)'
            return [
                base,
                f'("{country1}" AND "{country2}") AND (ceasefire OR diplomacy OR sanctions OR alliance)',
                f'("{country1}" AND "{country2}") AND (troops OR missile OR attack OR defense)'
            ][:k]
        if not context_text:
            return [query]
            
        try:
            llm = LLMClient()
            context_snippet = context_text[:2000]
            
            system_prompt = "You are an expert at optimizing search queries for the NewsAPI (v2). Respond ONLY with a JSON array of strings."
            user_prompt = f"""Based on the following simulation requirement and document context, generate exactly {k} distinct, concise NewsAPI search queries that will find relevant live news to contextualize this simulation.

Simulation Requirement: {query}
Country Pair: {country1 or "N/A"} vs {country2 or "N/A"}

Document Context:
{context_snippet}

Return a JSON array of {k} strings. Do not include any other text."""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            smart_queries = llm.chat_json(messages, temperature=0.3)
            if isinstance(smart_queries, list):
                # Filter out empty or non-string results
                smart_queries = [str(q).strip() for q in smart_queries if q]
                print(f"DEBUG: _generate_smart_news_queries - generated: {smart_queries}")
                return smart_queries[:k] if smart_queries else [query]
            return [query]
            
        except Exception as e:
            print(f"DEBUG: _generate_smart_news_queries - error: {e}")
            return [query]

    def _country_to_code(self, country: Optional[str]) -> Optional[str]:
        mapping = {
            "china": "CH",
            "india": "IN",
            "iran": "IR",
            "israel": "IS",
            "pakistan": "PK",
            "russia": "RS",
            "ukraine": "UP",
            "united kingdom": "UK",
            "united states": "US",
            "usa": "US",
            "us": "US"
        }
        if not country:
            return None
        return mapping.get(country.strip().lower())

    def _add_text_episode(self, graph_id: str, report_text: str) -> Optional[str]:
        uuids = self.client.graph.add(
            graph_id=graph_id,
            type="text",
            data=report_text
        )
        if isinstance(uuids, list) and len(uuids) > 0:
            return uuids[0]
        return uuids

    def _build_live_news_report(
        self,
        query: str,
        search_queries: List[str],
        news_items: List[Dict[str, Any]],
        country1: Optional[str],
        country2: Optional[str]
    ) -> str:
        report_lines = [
            f"### LIVE NEWS REPORT: {time.strftime('%Y-%m-%d')} ###",
            f"Country Pair: {country1 or 'N/A'} vs {country2 or 'N/A'}",
            f"Original Requirement: {query}",
            f"System Queries: {', '.join(search_queries)}",
            ""
        ]
        for i, item in enumerate(news_items, 1):
            report_lines.append(f"ARTICLE {i}:")
            report_lines.append(f"Title: {item.get('title', 'N/A')}")
            report_lines.append(f"Source: {item.get('source', {}).get('name', 'N/A')}")
            report_lines.append(f"Date: {item.get('publishedAt', 'N/A')}")
            report_lines.append(f"Summary: {item.get('description', 'N/A')}")
            report_lines.append("")
        report_lines.append("### END OF LIVE NEWS REPORT ###")
        return "\n".join(report_lines)

    def _build_historical_news_report(
        self,
        country1: Optional[str],
        country2: Optional[str],
        articles
    ) -> str:
        report_lines = [
            f"### HISTORICAL NEWS REPORT: {time.strftime('%Y-%m-%d')} ###",
            f"Country Pair: {country1 or 'N/A'} vs {country2 or 'N/A'}",
            ""
        ]
        for i, row in enumerate(articles.itertuples(index=False), 1):
            report_lines.append(f"ARTICLE {i}:")
            report_lines.append(f"Title: {getattr(row, 'Title', 'N/A')}")
            report_lines.append(f"Date: {getattr(row, 'Date', 'N/A')}")
            report_lines.append(f"URL: {getattr(row, 'URL', 'N/A')}")
            report_lines.append(f"Tone Score: {getattr(row, 'Tone_Score', 'N/A')}")
            report_lines.append(f"Mention Count: {getattr(row, 'Mention_Count', 'N/A')}")
            report_lines.append("")
        report_lines.append("### END OF HISTORICAL NEWS REPORT ###")
        return "\n".join(report_lines)

    def fetch_and_add_news(
        self,
        graph_id: str,
        query: str,
        limit: int = 5,
        context_text: Optional[str] = None,
        country1: Optional[str] = None,
        country2: Optional[str] = None,
        enable_live_news: bool = True,
        enable_historical_news: bool = False,
        live_news_limit: int = 5,
        historical_news_limit: int = 5
    ) -> Dict[str, Any]:
        """
        Fetch configured news context and add it to the graph as seed episodes.
        """
        episode_ids: List[str] = []
        evidence_signals: List[Dict[str, Any]] = []
        try:
            if enable_live_news and Config.NEWS_API_KEY:
                fetcher = LiveDataFetcher(api_key=Config.NEWS_API_KEY)
                search_queries = self._generate_smart_news_queries(
                    query,
                    context_text,
                    k=3,
                    country1=country1,
                    country2=country2
                )
                all_articles = []
                seen_urls = set()

                for s_query in search_queries:
                    try:
                        response = fetcher.fetch_recent_news(s_query, hours=168, page_size=live_news_limit)
                        for art in response.get('articles', []):
                            url = art.get('url')
                            if url and url not in seen_urls:
                                seen_urls.add(url)
                                all_articles.append(art)
                    except Exception as e:
                        logger.warning(f"News search failed for '{s_query}': {e}")

                if all_articles:
                    for article in all_articles[:live_news_limit]:
                        evidence_signals.append(
                            normalize_live_article(article, country1=country1, country2=country2)
                        )
                    live_report = self._build_live_news_report(
                        query,
                        search_queries,
                        all_articles[:live_news_limit],
                        country1,
                        country2
                    )
                    episode_id = self._add_text_episode(graph_id, live_report)
                    if episode_id:
                        episode_ids.append(episode_id)

            if enable_historical_news:
                historical_monitor = GDELTHistoricalMonitor()
                country1_code = self._country_to_code(country1)
                country2_code = self._country_to_code(country2)
                if country1_code and country2_code:
                    now = time.localtime()
                    year = now.tm_year
                    month = now.tm_mon - 1
                    if month == 0:
                        month = 12
                        year -= 1
                    historical_articles = historical_monitor.fetch_month_tension(
                        year=year,
                        month=month,
                        country1=country1_code,
                        country2=country2_code,
                        theme="MILITARY",
                        top_n=historical_news_limit
                    )
                    if historical_articles is not None and not historical_articles.empty:
                        for row in historical_articles.head(historical_news_limit).itertuples(index=False):
                            evidence_signals.append(
                                normalize_historical_article(row, country1=country1, country2=country2)
                            )
                        historical_report = self._build_historical_news_report(
                            country1,
                            country2,
                            historical_articles.head(historical_news_limit)
                        )
                        episode_id = self._add_text_episode(graph_id, historical_report)
                        if episode_id:
                            episode_ids.append(episode_id)

            evidence_summary = summarize_signals(evidence_signals, country1, country2)
            forecast_baseline = build_forecast_baseline(evidence_signals, country1, country2)
            evidence_digest = format_evidence_digest(
                evidence_signals,
                evidence_summary,
                forecast_baseline
            )
            if evidence_signals:
                digest_episode_id = self._add_text_episode(graph_id, evidence_digest)
                if digest_episode_id:
                    episode_ids.append(digest_episode_id)

            return {
                "episode_ids": episode_ids,
                "signals": evidence_signals,
                "summary": evidence_summary,
                "forecast_baseline": forecast_baseline,
                "evidence_digest": evidence_digest,
            }
        except Exception as e:
            import logging
            logger = logging.getLogger('mirofish.graph_builder')
            logger.error(f"Error fetching/adding live news: {str(e)}")
            evidence_summary = summarize_signals(evidence_signals, country1, country2)
            forecast_baseline = build_forecast_baseline(evidence_signals, country1, country2)
            return {
                "episode_ids": episode_ids,
                "signals": evidence_signals,
                "summary": evidence_summary,
                "forecast_baseline": forecast_baseline,
                "evidence_digest": format_evidence_digest(
                    evidence_signals,
                    evidence_summary,
                    forecast_baseline
                ),
            }
