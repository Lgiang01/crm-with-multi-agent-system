from unittest import TestCase
from sidecar.graph.nodes import make_agent_node
from sidecar.graph.nodes.resume import handle_resume_node
from sidecar.providers.mock import MockLLMProvider


class SidecarStateBaselineTestCase(TestCase):
    """
    Captures baseline sidecar behavior for operations_agent node and resume node.
    """

    def test_make_agent_node_operations(self):
        node = make_agent_node("OPERATIONS", MockLLMProvider())
        self.assertTrue(callable(node))

    def test_handle_resume_node_callable(self):
        self.assertTrue(callable(handle_resume_node))
        dummy_state = {
            "session_id": "test-session",
            "resume_action": "crm.convert_request",
            "decision": "APPROVED",
            "execution_state": "WAITING_HUMAN",
        }
        res = handle_resume_node(dummy_state)
        self.assertIn("execution_state", res)
        self.assertEqual(res["execution_state"], "COMPLETED")

