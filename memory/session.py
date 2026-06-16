"""
      Store the converstaion per session of user

"""

from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory

class SessionMemoryStore:

    def __init__(self, window_k: int = 10):
        self._k = window_k
        # stores raw message history per session
        self._sessions: dict[str, InMemoryChatMessageHistory] = {}

    def get_or_create(self, session_id: str) -> InMemoryChatMessageHistory:
        if session_id not in self._sessions:
            self._sessions[session_id] = InMemoryChatMessageHistory()
        return self._sessions[session_id]

    def load_memory(self, session_id: str) -> list:
        """Returns last k messages as a list."""
        history = self.get_or_create(session_id)
        messages = history.messages
        # apply window — keep only last k messages
        return messages[-self._k * 2:]  # *2 because each turn = human + AI

    def save_context(self, session_id: str, human_msg: str, ai_msg: str):
        """Save one turn of conversation."""
        history = self.get_or_create(session_id)
        history.add_user_message(human_msg)
        history.add_ai_message(ai_msg)

    def clear(self, session_id: str):
        if session_id in self._sessions:
            del self._sessions[session_id]

    def session_count(self) -> int:
        return len(self._sessions)

    def list_sessions(self) -> list[str]:
        return list(self._sessions.keys())
    

    #-- Redis backed version
    class RedisSessionMemoryStore:
    
        # Production version using Redis.
        # Drop-in replacement for SessionMemoryStore.

        # Usage:
        #     store = RedisSessionMemoryStore(redis_url="redis://localhost:6379")
        #     store.save_context("sess_001", "hello", "hi there!")
        #     history = store.load_memory("sess_001")
    

        def __init__(self, redis_url: str, window_k: int = 10, ttl_seconds: int = 3600):
            self._redis_url = redis_url
            self._window_k = window_k
            self._ttl_seconds = ttl_seconds
    

        def get_or_create(self, session_id: str):
            """Returns a RedisChatMessageHistory object for this session."""
            from langchain_community.chat_message_histories import RedisChatMessageHistory

            return RedisChatMessageHistory(
                session_id=session_id,
                url=self._redis_url,
                ttl=self._ttl_seconds,
            )

        def load_memory(self, session_id: str) -> list:
            """Returns last k messages from Redis."""
            history = self.get_or_create(session_id)
            messages = history.messages
            # apply sliding window — k turns = k*2 messages (human + AI each)
            return messages[-self._window_k * 2:]

        def save_context(self, session_id: str, human_msg: str, ai_msg: str):
            """Save one conversation turn to Redis."""
            history = self.get_or_create(session_id)
            history.add_user_message(human_msg)
            history.add_ai_message(ai_msg)

        def clear(self, session_id: str):
            """Delete session from Redis."""
            history = self.get_or_create(session_id)
            history.clear()