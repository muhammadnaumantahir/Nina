"""Explicit bounded dispatch for Nina's persisted task operations."""

from nina.sps.layers.software_dna.modules.capability_registry import TaskCapabilityRegistry


class CapabilityUnavailable(LookupError):
    """A requested executable capability is not active."""


class TaskDispatcher:
    def __init__(self, agenda):
        self.registry = TaskCapabilityRegistry()
        self._handlers = {
            "task.create": agenda.add,
            "task.edit": agenda.edit,
            "task.list": agenda.rows,
            "task.reminder": agenda.next_alert,
            "task.snooze": agenda.snooze,
            "task.complete": lambda key: agenda.change(key, "complete"),
            "task.reopen": lambda key: agenda.change(key, "reopen"),
            "task.dismiss": lambda key: agenda.change(key, "dismiss"),
            "task.remove": lambda key: agenda.change(key, "remove"),
        }
        if set(self._handlers) != {cap.capability_id for cap in self.registry.active()}:
            raise RuntimeError("Task dispatcher and baseline registry disagree.")

    def dispatch(self, capability_id: str, **arguments):
        capability = self.registry.resolve(capability_id)
        if capability is None:
            raise CapabilityUnavailable(capability_id)
        if set(arguments) != set(capability.inputs):
            raise ValueError(f"Invalid arguments for {capability_id}")
        return self._handlers[capability_id](**arguments)
