from django.contrib.auth.models import Group
from django.test import RequestFactory

from common.utils.helpers import get_department_id, USER_MODEL
from common.utils.usermiddleware import UserMiddleware
from crm.models import Request, Deal
from crm.utils.clarify_permission import clarify_permission
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db


class TestPermissionBaseline(BaseTestCase):
    """
    CHAR-PERM: Snapshot baseline hành vi phân quyền TRƯỚC KHI viết Service Layer.
    Covers Invariants: PERM-01, PERM-02, PERM-03.
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)
        cls.department = Group.objects.get(id=get_department_id(cls.owner))
        cls.manager = cls.owner
        cls.chief = USER_MODEL.objects.get(username="Garry.Chief")
        cls.admin = USER_MODEL.objects.get(username="Adam.Admin")

        # Use Valeria who has exactly 1 department group
        cls.operator = USER_MODEL.objects.get(username="Valeria.Operator.Global")

        # Other department and operator
        cls.other_dept = Group.objects.get(name='Bookkeeping')
        cls.other_operator = USER_MODEL.objects.create_user(username='other_op', password='pw')
        cls.other_operator.groups.add(Group.objects.get(name='operators'), cls.other_dept)

    def setUp(self):
        super().setUp()
        self.factory = RequestFactory()
        self.middleware = UserMiddleware(lambda r: None)
        self.req_obj = Request.objects.create(
            request_for='perm test',
            first_name='Perm',
            last_name='User',
            email='perm@test.com',
            owner=self.manager,
            department=self.department
        )

    def _apply_middleware(self, user):
        request = self.factory.get('/')
        request.user = user
        self.middleware(request)
        return request

    def test_char_perm_01_usermiddleware_flags_vs_db_resolution(self):
        """
        REF: PERM-01.
        Xác nhận UserMiddleware gán is_chief, is_superoperator, is_operator, is_manager vào request.user.
        Service ActorContext cần giải quyết trực tiếp từ DB mà không cần request.
        """
        req = self._apply_middleware(self.chief)
        self.assertTrue(req.user.is_chief)

        req_op = self._apply_middleware(self.operator)
        self.assertTrue(req_op.user.is_operator)

        req_mgr = self._apply_middleware(self.manager)
        self.assertTrue(req_mgr.user.is_manager)

    def test_char_perm_02_operator_cannot_access_cross_department(self):
        """
        REF: PERM-02.
        Operator không được thao tác chéo department (clarify_permission returns False).
        """
        req_same_dept = self._apply_middleware(self.operator)
        has_perm_same = clarify_permission(req_same_dept, self.req_obj)
        self.assertTrue(has_perm_same)

        req_other_dept = self._apply_middleware(self.other_operator)
        has_perm_cross = clarify_permission(req_other_dept, self.req_obj)
        self.assertFalse(has_perm_cross, "PERM-02 VIOLATION: Cross-department operator should be denied!")

    def test_char_perm_03_clarify_permission_write_check(self):
        """
        REF: PERM-03.
        Mọi write action phải đi qua clarify_permission check:
        - Superuser, Chief, Superoperator: True
        - Operator: True nếu cùng dept
        - Owner / Co-owner: True
        - Người ngoài không liên quan: False
        """
        # Superuser
        req_admin = self._apply_middleware(self.admin)
        self.assertTrue(clarify_permission(req_admin, self.req_obj))

        # Chief
        req_chief = self._apply_middleware(self.chief)
        self.assertTrue(clarify_permission(req_chief, self.req_obj))

        # Owner
        req_owner = self._apply_middleware(self.manager)
        self.assertTrue(clarify_permission(req_owner, self.req_obj))

        # Random user
        random_user = USER_MODEL.objects.create_user(username='stranger', password='pw')
        req_stranger = self._apply_middleware(random_user)
        self.assertFalse(clarify_permission(req_stranger, self.req_obj))
