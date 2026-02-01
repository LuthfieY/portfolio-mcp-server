"""
MongoDB Connector for MCP Server.
Provides access to local and dev MongoDB databases.
"""

import logging
from typing import Any
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


class MongoDBConnector:
    """Connector for MongoDB databases."""
    
    def __init__(self, uri: str, read_only: bool = True, timeout: int = 10):
        """
        Initialize MongoDB connector.
        
        Args:
            uri: MongoDB connection URI
            read_only: If True, prevent write operations
            timeout: Connection timeout in seconds
        """
        self.uri = uri
        self.read_only = read_only
        self.timeout = timeout * 1000  # Convert to milliseconds
        self.client: AsyncIOMotorClient | None = None
        self.db = None
        self.db_name = self._extract_db_name(uri)
    
    def _extract_db_name(self, uri: str) -> str:
        """Extract database name from MongoDB URI."""
        # Format: mongodb://host:port/database_name
        if '/' in uri:
            db_name = uri.split('/')[-1].split('?')[0]
            return db_name if db_name else "portfolio"
        return "portfolio"
    
    async def connect(self) -> None:
        """Establish connection to MongoDB."""
        if self.client is None:
            try:
                self.client = AsyncIOMotorClient(
                    self.uri,
                    serverSelectionTimeoutMS=self.timeout
                )
                self.db = self.client[self.db_name]
                # Test connection
                await self.client.admin.command('ping')
                logger.info(f"Connected to MongoDB: {self.db_name}")
            except PyMongoError as e:
                logger.error(f"Failed to connect to MongoDB: {e}")
                raise
    
    async def disconnect(self) -> None:
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            self.client = None
            logger.info("Disconnected from MongoDB")
    
    def _ensure_connected(self) -> None:
        """Ensure MongoDB connection is established."""
        if self.client is None:
            raise RuntimeError("MongoDB not connected. Call connect() first.")
    
    # ==========================================
    # Resources (Read Operations)
    # ==========================================
    
    async def list_collections(self) -> list[str]:
        """
        List all collections in the database.
        
        Returns:
            List of collection names
        """
        self._ensure_connected()
        try:
            collections = await self.db.list_collection_names()
            return collections
        except PyMongoError as e:
            logger.error(f"Failed to list collections: {e}")
            return []
    
    async def get_collection_stats(self, collection_name: str) -> dict[str, Any]:
        """
        Get statistics for a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Collection statistics
        """
        self._ensure_connected()
        try:
            stats = await self.db.command("collStats", collection_name)
            return {
                "count": stats.get("count", 0),
                "size": stats.get("size", 0),
                "avgObjSize": stats.get("avgObjSize", 0),
                "storageSize": stats.get("storageSize", 0),
                "indexes": stats.get("nindexes", 0)
            }
        except PyMongoError as e:
            logger.error(f"Failed to get stats for {collection_name}: {e}")
            return {}
    
    async def find_documents(
        self,
        collection_name: str,
        filter_query: dict[str, Any] = None,
        limit: int = 10,
        projection: dict[str, Any] = None
    ) -> list[dict[str, Any]]:
        """
        Find documents in a collection.
        
        Args:
            collection_name: Name of the collection
            filter_query: MongoDB filter query
            limit: Maximum number of documents to return
            projection: Fields to include/exclude
            
        Returns:
            List of documents
        """
        self._ensure_connected()
        try:
            collection = self.db[collection_name]
            cursor = collection.find(
                filter_query or {},
                projection=projection
            ).limit(limit)
            
            documents = []
            async for doc in cursor:
                # Convert ObjectId to string for JSON serialization
                if '_id' in doc:
                    doc['_id'] = str(doc['_id'])
                documents.append(doc)
            
            return documents
        except PyMongoError as e:
            logger.error(f"Failed to find documents in {collection_name}: {e}")
            return []
    
    async def sample_documents(self, collection_name: str, count: int = 5) -> list[dict[str, Any]]:
        """
        Get random sample of documents from a collection.
        
        Args:
            collection_name: Name of the collection
            count: Number of documents to sample
            
        Returns:
            List of sample documents
        """
        self._ensure_connected()
        try:
            collection = self.db[collection_name]
            pipeline = [{"$sample": {"size": count}}]
            
            documents = []
            async for doc in collection.aggregate(pipeline):
                if '_id' in doc:
                    doc['_id'] = str(doc['_id'])
                documents.append(doc)
            
            return documents
        except PyMongoError as e:
            logger.error(f"Failed to sample documents from {collection_name}: {e}")
            return []
    
    # ==========================================
    # Tools (Write Operations)
    # ==========================================
    
    async def insert_document(self, collection_name: str, document: dict[str, Any]) -> dict[str, Any]:
        """
        Insert a document into a collection.
        
        Args:
            collection_name: Name of the collection
            document: Document to insert
            
        Returns:
            Result with inserted ID
        """
        if self.read_only:
            raise PermissionError("MongoDB is in read-only mode. Set read_only=False to enable writes.")
        
        self._ensure_connected()
        try:
            collection = self.db[collection_name]
            result = await collection.insert_one(document)
            logger.info(f"Inserted document into {collection_name}: {result.inserted_id}")
            return {"inserted_id": str(result.inserted_id), "success": True}
        except PyMongoError as e:
            logger.error(f"Failed to insert document into {collection_name}: {e}")
            raise
    
    async def update_document(
        self,
        collection_name: str,
        filter_query: dict[str, Any],
        update_data: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Update documents in a collection.
        
        Args:
            collection_name: Name of the collection
            filter_query: Filter to match documents
            update_data: Update operations
            
        Returns:
            Update result
        """
        if self.read_only:
            raise PermissionError("MongoDB is in read-only mode. Set read_only=False to enable writes.")
        
        self._ensure_connected()
        try:
            collection = self.db[collection_name]
            result = await collection.update_many(filter_query, {"$set": update_data})
            logger.info(f"Updated {result.modified_count} documents in {collection_name}")
            return {
                "matched_count": result.matched_count,
                "modified_count": result.modified_count,
                "success": True
            }
        except PyMongoError as e:
            logger.error(f"Failed to update documents in {collection_name}: {e}")
            raise
    
    async def delete_document(self, collection_name: str, filter_query: dict[str, Any]) -> dict[str, Any]:
        """
        Delete documents from a collection.
        
        Args:
            collection_name: Name of the collection
            filter_query: Filter to match documents
            
        Returns:
            Delete result
        """
        if self.read_only:
            raise PermissionError("MongoDB is in read-only mode. Set read_only=False to enable writes.")
        
        self._ensure_connected()
        try:
            collection = self.db[collection_name]
            result = await collection.delete_many(filter_query)
            logger.info(f"Deleted {result.deleted_count} documents from {collection_name}")
            return {"deleted_count": result.deleted_count, "success": True}
        except PyMongoError as e:
            logger.error(f"Failed to delete documents from {collection_name}: {e}")
            raise
