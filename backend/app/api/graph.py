"""
Graph-related API routes.

Project context is persisted on the server so the frontend does not have to
send the full working state between requests.
"""

import traceback
import threading
from flask import request, jsonify

from . import graph_bp
from ..config import Config
from ..services.ontology_generator import OntologyGenerator
from ..services.graph_builder import GraphBuilderService
from ..services.text_processor import TextProcessor
from ..utils.logger import get_logger
from ..models.task import TaskManager, TaskStatus
from ..models.project import ProjectManager, ProjectStatus

# Logger instance.
logger = get_logger('mirofish.api')


def _parse_bounded_int(raw_value, default: int, minimum: int = 1, maximum: int = 20) -> int:
    """Parse an integer and clamp it to a safe range."""
    try:
        parsed = int(raw_value)
    except (TypeError, ValueError):
        parsed = default
    return max(minimum, min(parsed, maximum))

# ============== Project management endpoints ==============

@graph_bp.route('/project/<project_id>', methods=['GET'])
def get_project(project_id: str):
    """
    Get project details.
    """
    project = ProjectManager.get_project(project_id)

    if not project:
        return jsonify({
            "success": False,
            "error": f"Project not found: {project_id}"
        }), 404

    return jsonify({
        "success": True,
        "data": project.to_dict()
    })


@graph_bp.route('/project/list', methods=['GET'])
def list_projects():
    """
    List all projects.
    """
    limit = request.args.get('limit', 50, type=int)
    projects = ProjectManager.list_projects(limit=limit)

    return jsonify({
        "success": True,
        "data": [p.to_dict() for p in projects],
        "count": len(projects)
    })


@graph_bp.route('/project/<project_id>', methods=['DELETE'])
def delete_project(project_id: str):
    """
    Delete a project.
    """
    success = ProjectManager.delete_project(project_id)

    if not success:
        return jsonify({
            "success": False,
            "error": f"Project not found or deletion failed: {project_id}"
        }), 404

    return jsonify({
        "success": True,
        "message": f"Project deleted: {project_id}"
    })


@graph_bp.route('/project/<project_id>/reset', methods=['POST'])
def reset_project(project_id: str):
    """
    Reset project state so the graph can be rebuilt.
    """
    project = ProjectManager.get_project(project_id)

    if not project:
        return jsonify({
            "success": False,
            "error": f"Project not found: {project_id}"
        }), 404

    # Reset back to the ontology-generated state.
    if project.ontology:
        project.status = ProjectStatus.ONTOLOGY_GENERATED
    else:
        project.status = ProjectStatus.CREATED

    project.graph_id = None
    project.graph_build_task_id = None
    project.evidence_signals = []
    project.evidence_summary = None
    project.forecast_baseline = None
    project.error = None
    ProjectManager.save_project(project)

    return jsonify({
        "success": True,
        "message": f"Project reset: {project_id}",
        "data": project.to_dict()
    })


# ============== Endpoint 1: select countries and generate ontology ==============

@graph_bp.route('/ontology/generate', methods=['POST'])
def generate_ontology():
    """
    Endpoint 1: accept a country pair plus scenario text and generate an ontology.

    Request type: multipart/form-data

    Parameters:
        country1: first country (required)
        country2: second country (required)
        simulation_requirement: simulation requirement description (required)
        project_name: project name (optional)
        additional_context: additional context (optional)

    Returns:
        {
            "success": true,
            "data": {
                "project_id": "proj_xxxx",
                "ontology": {
                    "entity_types": [...],
                    "edge_types": [...],
                    "analysis_summary": "..."
                },
                "files": [...],
                "total_text_length": 12345
            }
        }
    """
    try:
        logger.info("=== Starting ontology generation ===")

        # Read form fields.
        simulation_requirement = request.form.get('simulation_requirement', '')
        project_name = request.form.get('project_name', '').strip()
        additional_context = request.form.get('additional_context', '')
        language = request.form.get('language', Config.LANGUAGE)
        enable_news = request.form.get('enable_news', 'true').lower() == 'true'
        enable_live_news = request.form.get('enable_live_news', str(Config.DEFAULT_ENABLE_LIVE_NEWS)).lower() == 'true'
        enable_historical_news = request.form.get('enable_historical_news', str(Config.DEFAULT_ENABLE_HISTORICAL_NEWS)).lower() == 'true'
        live_news_limit = _parse_bounded_int(request.form.get('live_news_limit'), Config.DEFAULT_LIVE_NEWS_LIMIT)
        historical_news_limit = _parse_bounded_int(request.form.get('historical_news_limit'), Config.DEFAULT_HISTORICAL_NEWS_LIMIT)

        logger.debug(f"Project name: {project_name}")
        logger.debug(f"Simulation requirement: {simulation_requirement[:100]}...")
        logger.debug(f"Enable news: {enable_news}")

        if not simulation_requirement:
            return jsonify({
                "success": False,
                "error": "Please provide simulation_requirement"
            }), 400

        country1 = request.form.get('country1', '').strip()
        country2 = request.form.get('country2', '').strip()

        if not country1 or not country2:
            return jsonify({
                "success": False,
                "error": "Please provide both country1 and country2"
            }), 400

        if country1 == country2:
            return jsonify({
                "success": False,
                "error": "country1 and country2 must be different"
            }), 400

        if not project_name:
            project_name = f"{country1} vs {country2} Prediction"

        # Create the project.
        project = ProjectManager.create_project(name=project_name)
        project.simulation_requirement = simulation_requirement
        project.country1 = country1
        project.country2 = country2
        project.enable_news = enable_news
        project.enable_live_news = enable_live_news
        project.enable_historical_news = enable_historical_news
        project.live_news_limit = live_news_limit
        project.historical_news_limit = historical_news_limit
        project.evidence_signals = []
        project.evidence_summary = None
        project.forecast_baseline = None
        logger.info(f"Created project: {project.project_id}")

        # Build a synthetic source document from the selected country pair and scenario.
        scenario_seed = f"""
Conflict prediction focus: {country1} and {country2}

Scenario requirement:
{simulation_requirement}

Use current war, military, geopolitical, escalation, diplomacy, sanctions, border, cyber, and alliance developments involving {country1} and {country2} as the primary real-world seed.
Track likely actors, institutions, military bodies, media organizations, diplomats, analysts, civilians, and alliance partners that could shape how events unfold next.
"""
        scenario_seed = TextProcessor.preprocess_text(scenario_seed)
        document_texts = [scenario_seed]
        all_text = scenario_seed
        project.files.append({
            "filename": f"{country1}_{country2}_war_news_seed.txt",
            "size": len(scenario_seed.encode('utf-8'))
        })

        # Save the extracted text.
        project.total_text_length = len(all_text)
        ProjectManager.save_extracted_text(project.project_id, all_text)
        logger.info(f"Text extraction complete: {len(all_text)} characters")

        # Generate the ontology.
        logger.info("Calling the LLM to generate the ontology...")
        generator = OntologyGenerator(language=language)
        ontology = generator.generate(
            document_texts=document_texts,
            simulation_requirement=simulation_requirement,
            additional_context=additional_context if additional_context else None
        )

        # Save the ontology to the project.
        entity_count = len(ontology.get("entity_types", []))
        edge_count = len(ontology.get("edge_types", []))
        logger.info(f"Ontology generated: {entity_count} entity types, {edge_count} edge types")

        project.ontology = {
            "entity_types": ontology.get("entity_types", []),
            "edge_types": ontology.get("edge_types", [])
        }
        project.analysis_summary = ontology.get("analysis_summary", "")
        project.status = ProjectStatus.ONTOLOGY_GENERATED
        project.evidence_signals = []
        project.evidence_summary = None
        project.forecast_baseline = None
        ProjectManager.save_project(project)
        logger.info(f"=== Ontology generation complete === project_id={project.project_id}")

        return jsonify({
            "success": True,
            "data": {
                "project_id": project.project_id,
                "project_name": project.name,
                "ontology": project.ontology,
                "analysis_summary": project.analysis_summary,
                "files": project.files,
                "country1": project.country1,
                "country2": project.country2,
                "enable_live_news": project.enable_live_news,
                "enable_historical_news": project.enable_historical_news,
                "live_news_limit": project.live_news_limit,
                "historical_news_limit": project.historical_news_limit,
                "evidence_summary": project.evidence_summary,
                "forecast_baseline": project.forecast_baseline,
                "total_text_length": project.total_text_length
            }
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


# ============== Endpoint 2: build graph ==============

@graph_bp.route('/build', methods=['POST'])
def build_graph():
    """
    Endpoint 2: build a graph from project_id.

    Request (JSON):
        {
            "project_id": "proj_xxxx",  // required, returned by endpoint 1
            "graph_name": "Graph Name", // optional
            "chunk_size": 500,          // optional, default 500
            "chunk_overlap": 50         // optional, default 50
        }

    Returns:
        {
            "success": true,
            "data": {
                "project_id": "proj_xxxx",
                "task_id": "task_xxxx",
                "message": "Graph build task started"
            }
        }
    """
    try:
        logger.info("=== Starting graph build ===")

        # Validate configuration.
        errors = []
        if not Config.ZEP_API_KEY:
            errors.append("ZEP_API_KEY is not configured")
        if errors:
            logger.error(f"Configuration errors: {errors}")
            return jsonify({
                "success": False,
                "error": "Configuration error: " + "; ".join(errors)
            }), 500

        # Parse the request.
        data = request.get_json() or {}
        project_id = data.get('project_id')
        logger.debug(f"Request params: project_id={project_id}")

        if not project_id:
            return jsonify({
                "success": False,
                "error": "Please provide project_id"
            }), 400

        # Load the project.
        project = ProjectManager.get_project(project_id)
        if not project:
            return jsonify({
                "success": False,
                "error": f"Project not found: {project_id}"
            }), 404

        # Validate the project state.
        force = data.get('force', False)  # Force rebuild

        if project.status == ProjectStatus.CREATED:
            return jsonify({
                "success": False,
                "error": "The project ontology has not been generated yet. Call /ontology/generate first."
            }), 400

        if project.status == ProjectStatus.GRAPH_BUILDING and not force:
            return jsonify({
                "success": False,
                "error": "Graph build is already in progress. To rebuild anyway, set force: true.",
                "task_id": project.graph_build_task_id
            }), 400

        # Reset state for a forced rebuild.
        if force and project.status in [ProjectStatus.GRAPH_BUILDING, ProjectStatus.FAILED, ProjectStatus.GRAPH_COMPLETED]:
            project.status = ProjectStatus.ONTOLOGY_GENERATED
            project.graph_id = None
            project.graph_build_task_id = None
            project.error = None

        # Resolve configuration.
        graph_name = data.get('graph_name', project.name or 'MiroFish Graph')
        chunk_size = data.get('chunk_size', project.chunk_size or Config.DEFAULT_CHUNK_SIZE)
        chunk_overlap = data.get('chunk_overlap', project.chunk_overlap or Config.DEFAULT_CHUNK_OVERLAP)
        enable_news = data.get('enable_news', project.enable_news)
        enable_live_news = data.get('enable_live_news', project.enable_live_news)
        enable_historical_news = data.get('enable_historical_news', project.enable_historical_news)
        live_news_limit = data.get('live_news_limit', project.live_news_limit)
        historical_news_limit = data.get('historical_news_limit', project.historical_news_limit)

        # Persist the project settings.
        project.chunk_size = chunk_size
        project.chunk_overlap = chunk_overlap
        project.enable_news = enable_news
        project.enable_live_news = enable_live_news
        project.enable_historical_news = enable_historical_news
        project.live_news_limit = live_news_limit
        project.historical_news_limit = historical_news_limit
        project.evidence_signals = []
        project.evidence_summary = None
        project.forecast_baseline = None

        # Load the extracted text.
        text = ProjectManager.get_extracted_text(project_id)
        if not text:
            return jsonify({
                "success": False,
                "error": "Extracted text content was not found"
            }), 400

        # Load the ontology.
        ontology = project.ontology
        if not ontology:
            return jsonify({
                "success": False,
                "error": "Ontology definition was not found"
            }), 400

        # Create the async task.
        task_manager = TaskManager()
        task_id = task_manager.create_task(f"Build graph: {graph_name}")
        logger.info(f"Created graph build task: task_id={task_id}, project_id={project_id}")

        # Update project state.
        project.status = ProjectStatus.GRAPH_BUILDING
        project.graph_build_task_id = task_id
        ProjectManager.save_project(project)

        # Launch the background task.
        def build_task():
            build_logger = get_logger('mirofish.build')
            try:
                build_logger.info(f"[{task_id}] Starting graph build...")
                task_manager.update_task(
                    task_id,
                    status=TaskStatus.PROCESSING,
                    message="Initializing graph builder..."
                )

                # Create the graph builder service.
                builder = GraphBuilderService(api_key=Config.ZEP_API_KEY)

                # Split text into chunks.
                task_manager.update_task(
                    task_id,
                    message="Splitting text into chunks...",
                    progress=5
                )
                chunks = TextProcessor.split_text(
                    text,
                    chunk_size=chunk_size,
                    overlap=chunk_overlap
                )
                total_chunks = len(chunks)

                # Create the graph.
                task_manager.update_task(
                    task_id,
                    message="Creating Zep graph...",
                    progress=10
                )
                graph_id = builder.create_graph(name=graph_name)

                # Persist graph_id on the project.
                project.graph_id = graph_id
                ProjectManager.save_project(project)

                # Apply the ontology.
                task_manager.update_task(
                    task_id,
                    message="Applying ontology definition...",
                    progress=15
                )
                builder.set_ontology(graph_id, ontology)

                # Fetch and add live news if enabled.
                if enable_news and (enable_live_news or enable_historical_news):
                    task_manager.update_task(
                        task_id,
                        message="Fetching and injecting configured news context...",
                        progress=20
                    )
                    context_text = text if text else ProjectManager.get_extracted_text(project_id)
                    news_bundle = builder.fetch_and_add_news(
                        graph_id, 
                        query=project.simulation_requirement,
                        context_text=context_text,
                        country1=project.country1,
                        country2=project.country2,
                        enable_live_news=enable_live_news,
                        enable_historical_news=enable_historical_news,
                        live_news_limit=live_news_limit,
                        historical_news_limit=historical_news_limit
                    )
                    news_episode_uuids = news_bundle.get("episode_ids", [])
                    project.evidence_signals = news_bundle.get("signals", [])
                    project.evidence_summary = news_bundle.get("summary")
                    project.forecast_baseline = news_bundle.get("forecast_baseline")
                    ProjectManager.save_project(project)
                    if news_episode_uuids:
                        logger.info(f"[{task_id}] Added news episodes: {news_episode_uuids}")
                        builder._wait_for_episodes(news_episode_uuids)
                
                # Add text batches. The callback signature is (msg, progress_ratio).
                def add_progress_callback(msg, progress_ratio):
                    progress = 15 + int(progress_ratio * 40)  # 15% - 55%
                    task_manager.update_task(
                        task_id,
                        message=msg,
                        progress=progress
                    )

                task_manager.update_task(
                    task_id,
                    message=f"Adding {total_chunks} text chunks...",
                    progress=15
                )

                episode_uuids = builder.add_text_batches(
                    graph_id,
                    chunks,
                    batch_size=3,
                    progress_callback=add_progress_callback
                )

                # Wait for Zep to finish processing each episode.
                task_manager.update_task(
                    task_id,
                    message="Waiting for Zep to process data...",
                    progress=55
                )

                def wait_progress_callback(msg, progress_ratio):
                    progress = 55 + int(progress_ratio * 35)  # 55% - 90%
                    task_manager.update_task(
                        task_id,
                        message=msg,
                        progress=progress
                    )

                builder._wait_for_episodes(episode_uuids, wait_progress_callback)

                # Fetch graph data.
                task_manager.update_task(
                    task_id,
                    message="Fetching graph data...",
                    progress=95
                )
                graph_data = builder.get_graph_data(graph_id)

                # Mark the project as completed.
                project.status = ProjectStatus.GRAPH_COMPLETED
                ProjectManager.save_project(project)

                node_count = graph_data.get("node_count", 0)
                edge_count = graph_data.get("edge_count", 0)
                build_logger.info(f"[{task_id}] Graph build complete: graph_id={graph_id}, nodes={node_count}, edges={edge_count}")

                # Mark the task complete.
                task_manager.update_task(
                    task_id,
                    status=TaskStatus.COMPLETED,
                    message="Graph build complete",
                    progress=100,
                    result={
                        "project_id": project_id,
                        "graph_id": graph_id,
                        "node_count": node_count,
                        "edge_count": edge_count,
                        "chunk_count": total_chunks
                    }
                )

            except Exception as e:
                # Mark the project as failed.
                build_logger.error(f"[{task_id}] Graph build failed: {str(e)}")
                build_logger.debug(traceback.format_exc())

                project.status = ProjectStatus.FAILED
                project.error = str(e)
                ProjectManager.save_project(project)

                task_manager.update_task(
                    task_id,
                    status=TaskStatus.FAILED,
                    message=f"Build failed: {str(e)}",
                    error=traceback.format_exc()
                )

        # Start the background thread.
        thread = threading.Thread(target=build_task, daemon=True)
        thread.start()

        return jsonify({
            "success": True,
            "data": {
                "project_id": project_id,
                "task_id": task_id,
                "message": "Graph build task started. Query progress via /task/{task_id}."
            }
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


# ============== Task query endpoints ==============

@graph_bp.route('/task/<task_id>', methods=['GET'])
def get_task(task_id: str):
    """
    Query task status.
    """
    task = TaskManager().get_task(task_id)

    if not task:
        return jsonify({
            "success": False,
            "error": f"Task not found: {task_id}"
        }), 404

    return jsonify({
        "success": True,
        "data": task.to_dict()
    })


@graph_bp.route('/tasks', methods=['GET'])
def list_tasks():
    """
    List all tasks.
    """
    tasks = TaskManager().list_tasks()

    return jsonify({
        "success": True,
        "data": [t.to_dict() for t in tasks],
        "count": len(tasks)
    })


# ============== Graph data endpoints ==============

@graph_bp.route('/data/<graph_id>', methods=['GET'])
def get_graph_data(graph_id: str):
    """
    Get graph data (nodes and edges).
    """
    try:
        if not Config.ZEP_API_KEY:
            return jsonify({
                "success": False,
                "error": "ZEP_API_KEY is not configured"
            }), 500

        builder = GraphBuilderService(api_key=Config.ZEP_API_KEY)
        graph_data = builder.get_graph_data(graph_id)

        return jsonify({
            "success": True,
            "data": graph_data
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@graph_bp.route('/delete/<graph_id>', methods=['DELETE'])
def delete_graph(graph_id: str):
    """
    Delete a Zep graph.
    """
    try:
        if not Config.ZEP_API_KEY:
            return jsonify({
                "success": False,
                "error": "ZEP_API_KEY is not configured"
            }), 500

        builder = GraphBuilderService(api_key=Config.ZEP_API_KEY)
        builder.delete_graph(graph_id)

        return jsonify({
            "success": True,
            "message": f"Graph deleted: {graph_id}"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500
