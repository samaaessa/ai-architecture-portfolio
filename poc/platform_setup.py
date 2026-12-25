"""Connects all the components."""
import identity
from assistant import Assistant
from chat_api import ChatAPI
from gateway import Gateway
from ingestion import Ingestion
from monitoring import Monitoring
from store import Store
from vector_db import VectorDatabase


class Platform:
    def __init__(self, gateway=None, database=None):
        self.store, self.gateway = Store(), gateway or Gateway()
        self.database = database or VectorDatabase()
        self.monitoring = Monitoring(self.store, self.gateway)
        self.chat_api = ChatAPI(Assistant(self.store, self.gateway, self.database, self.monitoring))
        if database is None:
            self.ingestion = Ingestion(self.store, self.database)
            version, self.first_report = self.ingestion.create_candidate()
            self.ingestion.publish(identity.login("omar"), version)
