"""MongoDB connection management using PyMongo."""

import logging
from typing import Optional
from pymongo import MongoClient
from pymongo.database import Database

from src.config import get_settings

logger = logging.getLogger("voiceguard.database")


class MongoManager:
    """Manages the PyMongo client lifecycle and database handle."""

    def __init__(self) -> None:
        self._client: Optional[MongoClient] = None
        self._db: Optional[Database] = None

    def connect(self, uri: Optional[str] = None, db_name: Optional[str] = None) -> Database:
        """Connect to MongoDB and return the database instance."""
        settings = get_settings()
        target_uri = uri or settings.mongodb_uri
        target_db = db_name or settings.mongodb_db_name

        if self._client is None:
            self._client = MongoClient(
                target_uri,
                maxPoolSize=100,
                minPoolSize=5,
                serverSelectionTimeoutMS=5000,
                retryWrites=True,
            )
            self._db = self._client[target_db]
            logger.info("Connected to MongoDB database: %s", target_db)
        return self._db

    def set_database(self, db: Database) -> None:
        """Inject a database instance (primarily for isolated testing)."""
        self._db = db

    @property
    def db(self) -> Database:
        """Return the active database handle, connecting if needed."""
        if self._db is None:
            return self.connect()
        return self._db

    def ping(self) -> bool:
        """Verify MongoDB connectivity."""
        try:
            self.db.command("ping")
            return True
        except Exception as exc:
            logger.error("MongoDB ping failed: %s", exc)
            return False

    def close(self) -> None:
        """Close the MongoDB client connection."""
        if self._client is not None:
            self._client.close()
            self._client = None
            self._db = None
            logger.info("Closed MongoDB connection")


mongo_manager = MongoManager()


def get_db() -> Database:
    """FastAPI dependency to obtain the active MongoDB database."""
    return mongo_manager.db
