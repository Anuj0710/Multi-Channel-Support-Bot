"""
      Store the converstaion per session of user

"""

from langchain.memory import ConversationBufferMemory
from langchain_commounity.chat_message_histories import ChatMessageHistory

class SessionMemoryStore:

    def __init__(self, window_k : int = 10):
        self._k = window_k
        self._sessions : dict[str, ConversationBufferWindowMemory] = {}
    
    def get_or_create(self, session_id : str) -> ConversationBufferWindowMemory:
        if session_id not in self._sessions:
            self._sessions[session_id] = ConversationBufferWindowMemory(
                k=self._k,
                memory_key = "history",
                return_messages= True,
                human_prefix = "Customer",
                ai_prefix = "Support Agent",
                )
            return self._sessions[session_id]
    
    def clear(self, session_id: str):
        if session_id in self._sessions:
            self._sessions[session_id].clear()
            del self._sessions[session_id]
    
    def list_sessions(self) -> list[str]:
        return list[str](self._sessions.keys())

    def session_count(self)-> int:
        return len(self._sessions)
    

    #-- Redis backed version
    class RedisSessionMemoryStore:


        def __init__(self,redis_url: str, window_k : int = 10, ttl_seconds: int = 3600):
            self._redis_url = redis_url
            self._window_k = window_k
            self._ttl_seconds = ttl_seconds

        
        def get_or_create(self,session_id: str)-> ConversationBufferWindowMemory:
            from langchain_community.chat_message_histories import RedisChatMessageHistory
            history = RedisChatMessageHistory(
                session_id=session_id,
                url = self._redis_url,
                ttl = self._ttl,
            )
            return ConversationBufferWindowMemory(
                k=self._window_k,
                chat_memory = "history",
                memory_key="history",
                return_messages= True,
                human_prefix = "Customer",
                ai_prefix = "Support Agent",
            )