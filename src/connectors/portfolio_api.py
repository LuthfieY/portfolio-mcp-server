"""
Portfolio API Connector for MCP Server.
Connects to the FastAPI backend to manage portfolio projects.
"""

import httpx
import logging
from typing import Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class PortfolioAPIConnector:
    """Connector for Portfolio FastAPI backend."""
    
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 30):
        """
        Initialize the Portfolio API connector.
        
        Args:
            base_url: Base URL of the FastAPI backend
            username: Admin username for authentication
            password: Admin password
            timeout: HTTP request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.timeout = timeout
        self.token: str | None = None
        self.token_expires: datetime | None = None
        self.client = httpx.AsyncClient(timeout=timeout)
    
    async def _ensure_authenticated(self) -> None:
        """Ensure we have a valid JWT token."""
        if self.token and self.token_expires and datetime.now() < self.token_expires:
            return  # Token still valid
        
        # Login to get new token
        try:
            response = await self.client.post(
                f"{self.base_url}/api/auth/login",
                data={
                    "username": self.username,
                    "password": self.password
                }
            )
            response.raise_for_status()
            data = response.json()
            
            self.token = data.get("access_token")
            # Assume token expires in 30 minutes (adjust based on your backend)
            self.token_expires = datetime.now() + timedelta(minutes=25)
            
            logger.info("Successfully authenticated with Portfolio API")
        except httpx.HTTPError as e:
            logger.error(f"Authentication failed: {e}")
            raise
    
    async def _request(self, method: str, endpoint: str, **kwargs) -> dict[str, Any]:
        """
        Make an authenticated request to the API.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint (without base URL)
            **kwargs: Additional arguments for httpx request
            
        Returns:
            Response data as dictionary
        """
        await self._ensure_authenticated()
        
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self.token}"
        
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = await self.client.request(
                method=method,
                url=url,
                headers=headers,
                **kwargs
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"API request failed: {method} {url} - {e}")
            raise
    
    # ==========================================
    # Resources (Read Operations)
    # ==========================================
    
    async def list_projects(self) -> list[dict[str, Any]]:
        """
        List all portfolio projects.
        
        Returns:
            List of project dictionaries
        """
        try:
            data = await self._request("GET", "/api/project/")
            return data
        except Exception as e:
            logger.error(f"Failed to list projects: {e}")
            return []
    
    async def get_project(self, project_id: str) -> dict[str, Any] | None:
        """
        Get a specific project by ID.
        
        Args:
            project_id: Project ID
            
        Returns:
            Project dictionary or None if not found
        """
        try:
            data = await self._request("GET", f"/api/project/{project_id}")
            return data
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            logger.error(f"Failed to get project {project_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Failed to get project {project_id}: {e}")
            return None
    
    async def health_check(self) -> dict[str, Any]:
        """
        Check API health.
        
        Returns:
            Health status dictionary
        """
        try:
            response = await self.client.get(f"{self.base_url}/")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {"status": "error", "message": str(e)}
    
    # ==========================================
    # Tools (Write Operations)
    # ==========================================
    
    async def create_project(self, project_data: dict[str, Any]) -> dict[str, Any]:
        """
        Create a new portfolio project.
        
        Args:
            project_data: Project data (title, description, tags, etc.)
            
        Returns:
            Created project dictionary
        """
        try:
            await self._ensure_authenticated()
            
            headers = {"Authorization": f"Bearer {self.token}"}
            url = f"{self.base_url}/api/project/"
            
            # Prepare form data (API expects multipart/form-data)
            form_data = {
                "title": project_data.get("title", ""),
                "description": project_data.get("description", ""),
                "category": project_data.get("category", ""),
                "project_url": project_data.get("project_url", ""),
                "github_url": project_data.get("github_url", ""),
            }
            
            # Tags should be comma-separated string
            tags = project_data.get("tags", [])
            if isinstance(tags, list):
                form_data["tags"] = ",".join(tags)
            else:
                form_data["tags"] = tags or ""
            
            # For image, we need to handle file upload
            # If no image provided, use placeholder image
            import os
            from pathlib import Path
            
            image_path = None
            if "image" in project_data and project_data["image"]:
                # If image path is provided
                if os.path.exists(project_data["image"]):
                    image_path = project_data["image"]
            
            # Fallback to placeholder image
            if not image_path:
                placeholder_path = Path(__file__).resolve().parent.parent.parent / "image" / "placeholder.png"
                if placeholder_path.exists():
                    image_path = str(placeholder_path)
            
            if image_path:
                files = {"image": ("placeholder.png", open(image_path, "rb"), "image/png")}
                response = await self.client.post(url, headers=headers, data=form_data, files=files)
            else:
                # Try without image - API might require it
                response = await self.client.post(url, headers=headers, data=form_data)
            
            response.raise_for_status()
            result = response.json()
            logger.info(f"Created project: {project_data.get('title')}")
            return result
        except Exception as e:
            logger.error(f"Failed to create project: {e}")
            return {"success": False, "error": str(e)}
    
    async def update_project(self, project_id: str, project_data: dict[str, Any]) -> dict[str, Any]:
        """
        Update an existing project.
        
        Args:
            project_id: Project ID
            project_data: Updated project data
            
        Returns:
            Updated project dictionary
        """
        try:
            await self._ensure_authenticated()
            
            headers = {"Authorization": f"Bearer {self.token}"}
            url = f"{self.base_url}/api/project/{project_id}"
            
            # Prepare form data
            form_data = {}
            
            # Map standard fields
            if "title" in project_data:
                form_data["title"] = project_data["title"]
            if "description" in project_data:
                form_data["description"] = project_data["description"]
            if "category" in project_data:
                form_data["category"] = project_data["category"]
            if "project_url" in project_data:
                form_data["project_url"] = project_data["project_url"]
            if "github_url" in project_data:
                form_data["github_url"] = project_data["github_url"]
                
             # Tags should be comma-separated string if present
            if "tags" in project_data:
                tags = project_data["tags"]
                if isinstance(tags, list):
                    form_data["tags"] = ",".join(tags)
                else:
                    form_data["tags"] = tags
            
            # Handle image if provided (though usually update doesn't require it unless changed)
            import os
            image_path = None
            if "image" in project_data and project_data["image"]:
                if os.path.exists(project_data["image"]):
                    image_path = project_data["image"]
            
            if image_path:
                files = {"image": (os.path.basename(image_path), open(image_path, "rb"), "image/png")} # simplified assumption
                response = await self.client.put(url, headers=headers, data=form_data, files=files)
            else:
                 # Even without files, we send data=form_data to send as multipart/form-encoded or url-encoded
                response = await self.client.put(url, headers=headers, data=form_data)

            response.raise_for_status()
            logger.info(f"Updated project: {project_id}")
            return response.json()
        except Exception as e:
            logger.error(f"Failed to update project {project_id}: {e}")
            raise
    
    async def delete_project(self, project_id: str) -> dict[str, Any]:
        """
        Delete a project.
        
        Args:
            project_id: Project ID
            
        Returns:
            Deletion confirmation
        """
        try:
            data = await self._request("DELETE", f"/api/project/{project_id}")
            logger.info(f"Deleted project: {project_id}")
            return data
        except Exception as e:
            logger.error(f"Failed to delete project {project_id}: {e}")
            raise
    
    async def trigger_sync_all(self) -> dict[str, Any]:
        """
        Trigger synchronization between MongoDB and Qdrant.
        
        Returns:
            Sync result dictionary
        """
        try:
            logger.info("Triggering full sync (MongoDB -> Qdrant)...")
            data = await self._request("POST", "/api/project/sync-all")
            logger.info("Sync completed successfully")
            return data
        except Exception as e:
            logger.error(f"Failed to trigger sync: {e}")
            return {"success": False, "error": str(e)}
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()
