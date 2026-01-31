from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import json
import asyncio
from typing import Dict, Any
import time

router = APIRouter()

# In-memory store for task progress (in production, use Redis or database)
task_progress_store: Dict[str, Dict[str, Any]] = {}

class SSEManager:
    def __init__(self):
        self.connections = []
    
    async def connect(self, connection):
        self.connections.append(connection)
    
    def disconnect(self, connection):
        if connection in self.connections:
            self.connections.remove(connection)
    
    async def broadcast(self, event: str, data: Any, task_id: str = None):
        message = {
            "event": event,
            "data": data,
            "timestamp": time.time()
        }
        if task_id:
            message["task_id"] = task_id
            
        json_message = f"data: {json.dumps(message)}\n\n"
        
        disconnected = []
        for connection in self.connections:
            try:
                await connection(json_message.encode("utf-8"))
            except Exception:
                disconnected.append(connection)
        
        # Remove disconnected connections
        for conn in disconnected:
            self.disconnect(conn)

sse_manager = SSEManager()


def create_sse_event(event_type: str, data: Any, task_id: str = None):
    """Helper to create SSE event"""
    event = {
        "type": event_type,
        "data": data,
        "timestamp": time.time()
    }
    if task_id:
        event["task_id"] = task_id
    return f"data: {json.dumps(event)}\n\n"


# Global connections for history page updates
# NOTE: This route MUST be defined before /sse/{task_id} to avoid being matched as task_id="history"
history_connections = []

@router.get("/sse/history")
async def sse_history_endpoint():
    """SSE endpoint for real-time history/task list updates"""
    async def event_generator():
        queue = asyncio.Queue()
        history_connections.append(queue)
        try:
            # Send initial connection confirmation
            yield create_sse_event("connected", {"message": "Connected to history updates"})
            
            # Listen for updates
            while True:
                try:
                    # Wait for updates with timeout for keep-alive
                    data = await asyncio.wait_for(queue.get(), timeout=30)
                    yield create_sse_event("task_update", data)
                except asyncio.TimeoutError:
                    # Send keep-alive ping
                    yield create_sse_event("ping", {"timestamp": time.time()})
                    
        except asyncio.CancelledError:
            pass
        except Exception as e:
            yield create_sse_event("error", {"error": str(e)})
        finally:
            if queue in history_connections:
                history_connections.remove(queue)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        }
    )


@router.get("/sse/{task_id}")
async def sse_endpoint(task_id: str):
    """SSE endpoint for real-time task updates"""
    async def event_generator():
        try:
            # Send initial connection confirmation
            yield create_sse_event("connected", {"message": "Connected to task updates", "task_id": task_id})
            
            # Send current progress if available
            if task_id in task_progress_store:
                yield create_sse_event("progress", task_progress_store[task_id], task_id)
            
            # Listen for updates (simulated with periodic checks)
            while True:
                # Check for updates in the task progress store
                if task_id in task_progress_store:
                    progress_data = task_progress_store[task_id]
                    yield create_sse_event("progress", progress_data, task_id)
                    
                    # If task is completed, closed the stream
                    if progress_data.get("status") in ["completed", "failed", "cancelled"]:
                        break
                
                # Sleep before next check
                await asyncio.sleep(1)
                
        except asyncio.CancelledError:
            # Client disconnected
            pass
        except Exception as e:
            yield create_sse_event("error", {"error": str(e)}, task_id)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        }
    )


def update_task_progress_sync(task_id: str, progress_data: Dict[str, Any]):
    """Synchronous version of update_task_progress for call from non-async contexts"""
    task_progress_store[task_id] = {
        **progress_data,
        "updated_at": time.time()
    }

async def update_task_progress(task_id: str, progress_data: Dict[str, Any]):
    """Update task progress in the store and broadcast to SSE clients.
    This can be called from other parts of the system (e.g., tasks.py)."""
    task_progress_store[task_id] = {
        **progress_data,
        "updated_at": time.time()
    }
    
    # Broadcast the update to all connected clients
    await sse_manager.broadcast("progress", progress_data, task_id)
    
    # Also broadcast to history page connections
    await broadcast_task_update({
        "task_id": task_id,
        **progress_data
    })


@router.post("/update-progress/{task_id}")
async def update_task_progress_endpoint(task_id: str, progress_data: Dict[str, Any]):
    """HTTP endpoint to update task progress from external services"""
    await update_task_progress(task_id, progress_data)
    return {"status": "updated", "task_id": task_id}


async def broadcast_task_update(task_data: Dict[str, Any]):
    """Broadcast task update to all history page connections"""
    for queue in history_connections:
        try:
            await queue.put(task_data)
        except Exception:
            pass


@router.get("/validate-face/{task_id}")
async def get_face_validation_result(task_id: str):
    """Get face validation result via SSE"""
    async def validation_generator():
        try:
            # Simulate face validation process
            yield create_sse_event("validation_start", {"message": "Starting face validation", "task_id": task_id})
            
            # Simulate validation delay
            await asyncio.sleep(1)
            
            # In a real implementation, this would check the actual validation result
            # For now, we'll simulate based on stored results
            if task_id in task_progress_store and 'validation_result' in task_progress_store[task_id]:
                result = task_progress_store[task_id]['validation_result']
                yield create_sse_event("validation_result", result, task_id)
            else:
                yield create_sse_event("validation_result", {"valid": False, "message": "Validation not completed"}, task_id)
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            yield create_sse_event("error", {"error": str(e)}, task_id)
    
    return StreamingResponse(
        validation_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        }
    )