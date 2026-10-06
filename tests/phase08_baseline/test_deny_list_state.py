from django.test import SimpleTestCase
from agent_runtime.policy.deny_list import STATIC_DENY_MUTATIONS


class DenyListStateBaselineTestCase(SimpleTestCase):
    """
    Captures baseline policy deny-list (INVAR-P08-04).
    Verifies that crm.merge_counterparty, crm.delete_request, etc., are hard blocked.
    """

    def test_static_deny_mutations_content(self):
        denied_actions = set(STATIC_DENY_MUTATIONS)
        self.assertIn("crm.merge_counterparty", denied_actions)
        self.assertIn("crm.delete_request", denied_actions)
        self.assertIn("crm.delete_contact", denied_actions)
        self.assertIn("crm.delete_company", denied_actions)

    def test_prohibited_actions_cannot_be_empty(self):
        self.assertGreater(len(STATIC_DENY_MUTATIONS), 0)

