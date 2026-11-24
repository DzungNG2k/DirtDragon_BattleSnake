from typing import Optional

class AgentTimeoutError(Exception):
    def __init__(self, timeout: float, acting_time: Optional[float]=None):
        """
        :param timeout: Max time that is given
        :param acting_time: If available: Time the agent took in reality
        """
        self.timeout = timeout
        self.acting_time = acting_time if acting_time is not None else "Unknown"

    def __repr__(self):
        return f"AgentTimeoutError(timeout={self.timeout}, acting_time={self.acting_time})"
