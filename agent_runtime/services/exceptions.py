"""
Governance Exceptions for Agent Runtime.
Defines shared exception hierarchy for Approval, Rejection, and Reconciliation services.
Enforces INVAR-P05-02 and INVAR-P05-04.
"""


class GovernanceError(Exception):
    """Base exception for all Agent Runtime governance operations."""
    pass


class ProposalNotClaimable(GovernanceError):
    """
    Raised when a proposal cannot be claimed or transitioned due to an invalid status
    or because the proposal does not exist.
    """
    pass


class RevisionConflict(GovernanceError):
    """
    Raised when optimistic locking validation fails (expected_revision != proposal.revision).
    """
    def __init__(self, message: str, expected_revision=None, current_revision=None):
        super().__init__(message)
        self.expected_revision = expected_revision
        self.current_revision = current_revision


class AlreadyClaimed(GovernanceError):
    """
    Raised when a proposal is actively claimed by another actor or worker.
    """
    def __init__(self, message: str, claimed_by=None, claim_token: str = '', expires_at=None):
        super().__init__(message)
        self.claimed_by = claimed_by
        self.claim_token = claim_token
        self.expires_at = expires_at


class InsufficientPermission(GovernanceError):
    """
    Raised when an actor lacks the necessary role or authority to perform the action.
    """
    pass


class CrossDepartmentAccess(InsufficientPermission):
    """
    Raised when a Chief attempts to approve or reject a proposal outside their assigned department (PERM-02).
    """
    pass


class InvalidRejectionReason(GovernanceError):
    """
    Raised when the rejection reason is invalid, empty, or too short (< 10 chars).
    """
    pass
