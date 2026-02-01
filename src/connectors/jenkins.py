"""
Jenkins Connector for MCP Server.
Provides access to Jenkins CI/CD system.
"""

import logging
from typing import Any
import jenkins
from jenkins import Jenkins, JenkinsException

logger = logging.getLogger(__name__)


class JenkinsConnector:
    """Connector for Jenkins CI/CD."""
    
    def __init__(self, url: str, username: str, api_token: str):
        """
        Initialize Jenkins connector.
        
        Args:
            url: Jenkins server URL
            username: Jenkins username
            api_token: Jenkins API token
        """
        self.url = url.rstrip("/")
        self.username = username
        self.api_token = api_token
        self.server: Jenkins | None = None
    
    def connect(self) -> None:
        """Establish connection to Jenkins."""
        try:
            self.server = Jenkins(
                self.url,
                username=self.username,
                password=self.api_token
            )
            # Test connection
            _ = self.server.get_whoami()
            logger.info(f"Connected to Jenkins: {self.url}")
        except JenkinsException as e:
            logger.error(f"Failed to connect to Jenkins: {e}")
            raise
    
    def _ensure_connected(self) -> None:
        """Ensure Jenkins connection is established."""
        if self.server is None:
            raise RuntimeError("Jenkins not connected. Call connect() first.")
    
    # ==========================================
    # Resources (Read Operations)
    # ==========================================
    
    def list_jobs(self) -> list[dict[str, Any]]:
        """
        List all Jenkins jobs.
        
        Returns:
            List of job information
        """
        self._ensure_connected()
        try:
            jobs = self.server.get_jobs()
            return [{
                "name": job["name"],
                "url": job["url"],
                "color": job.get("color", "unknown")
            } for job in jobs]
        except JenkinsException as e:
            logger.error(f"Failed to list jobs: {e}")
            return []
    
    def get_job_info(self, job_name: str) -> dict[str, Any]:
        """
        Get information about a specific job.
        
        Args:
            job_name: Name of the Jenkins job
            
        Returns:
            Job information dictionary
        """
        self._ensure_connected()
        try:
            info = self.server.get_job_info(job_name)
            return {
                "name": info["name"],
                "url": info["url"],
                "description": info.get("description", ""),
                "buildable": info.get("buildable", False),
                "last_build": info.get("lastBuild", {}).get("number") if info.get("lastBuild") else None,
                "last_successful_build": info.get("lastSuccessfulBuild", {}).get("number") if info.get("lastSuccessfulBuild") else None,
                "last_failed_build": info.get("lastFailedBuild", {}).get("number") if info.get("lastFailedBuild") else None,
            }
        except JenkinsException as e:
            logger.error(f"Failed to get job info for {job_name}: {e}")
            return {}
    
    def get_build_info(self, job_name: str, build_number: int) -> dict[str, Any]:
        """
        Get information about a specific build.
        
        Args:
            job_name: Name of the Jenkins job
            build_number: Build number
            
        Returns:
            Build information dictionary
        """
        self._ensure_connected()
        try:
            info = self.server.get_build_info(job_name, build_number)
            return {
                "number": info["number"],
                "url": info["url"],
                "result": info.get("result", "UNKNOWN"),
                "building": info.get("building", False),
                "duration": info.get("duration", 0),
                "timestamp": info.get("timestamp", 0),
                "description": info.get("description", ""),
            }
        except JenkinsException as e:
            logger.error(f"Failed to get build info for {job_name} #{build_number}: {e}")
            return {}
    
    def get_build_console_output(self, job_name: str, build_number: int) -> str:
        """
        Get console output of a build.
        
        Args:
            job_name: Name of the Jenkins job
            build_number: Build number
            
        Returns:
            Console output as string
        """
        self._ensure_connected()
        try:
            output = self.server.get_build_console_output(job_name, build_number)
            return output
        except JenkinsException as e:
            logger.error(f"Failed to get console output for {job_name} #{build_number}: {e}")
            return f"Error: {str(e)}"
    
    def get_last_build_status(self, job_name: str) -> dict[str, Any]:
        """
        Get status of the last build.
        
        Args:
            job_name: Name of the Jenkins job
            
        Returns:
            Last build status
        """
        self._ensure_connected()
        try:
            job_info = self.server.get_job_info(job_name)
            last_build = job_info.get("lastBuild")
            
            if not last_build:
                return {"status": "no_builds", "message": "No builds found"}
            
            build_number = last_build["number"]
            build_info = self.server.get_build_info(job_name, build_number)
            
            return {
                "number": build_number,
                "result": build_info.get("result", "UNKNOWN"),
                "building": build_info.get("building", False),
                "url": build_info["url"],
                "timestamp": build_info.get("timestamp", 0),
            }
        except JenkinsException as e:
            logger.error(f"Failed to get last build status for {job_name}: {e}")
            return {"status": "error", "message": str(e)}
    
    # ==========================================
    # Tools (Write Operations)
    # ==========================================
    
    def trigger_build(self, job_name: str, parameters: dict[str, Any] = None) -> dict[str, Any]:
        """
        Trigger a Jenkins build.
        
        Args:
            job_name: Name of the Jenkins job
            parameters: Build parameters (if job is parameterized)
            
        Returns:
            Build trigger result
        """
        self._ensure_connected()
        try:
            if parameters:
                queue_number = self.server.build_job(job_name, parameters)
            else:
                queue_number = self.server.build_job(job_name)
            
            logger.info(f"Triggered build for {job_name}, queue number: {queue_number}")
            return {
                "success": True,
                "job_name": job_name,
                "queue_number": queue_number,
                "message": f"Build triggered successfully"
            }
        except JenkinsException as e:
            logger.error(f"Failed to trigger build for {job_name}: {e}")
            return {
                "success": False,
                "job_name": job_name,
                "error": str(e)
            }
    
    def stop_build(self, job_name: str, build_number: int) -> dict[str, Any]:
        """
        Stop a running build.
        
        Args:
            job_name: Name of the Jenkins job
            build_number: Build number to stop
            
        Returns:
            Stop result
        """
        self._ensure_connected()
        try:
            self.server.stop_build(job_name, build_number)
            logger.info(f"Stopped build {job_name} #{build_number}")
            return {
                "success": True,
                "job_name": job_name,
                "build_number": build_number,
                "message": "Build stopped successfully"
            }
        except JenkinsException as e:
            logger.error(f"Failed to stop build {job_name} #{build_number}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
