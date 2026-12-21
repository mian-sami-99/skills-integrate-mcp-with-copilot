import unittest
from unittest.mock import patch

from fastapi import HTTPException, Response
from starlette.requests import Request

from src.app import TeacherCredentials, app, login_teacher
from src.auth import (
    SESSION_COOKIE,
    SESSION_TTL_SECONDS,
    create_session_token,
    get_teacher_from_token,
    hash_password,
    require_teacher,
    verify_password,
)


class TeacherAuthenticationTests(unittest.TestCase):
    def test_password_hash_verifies_only_matching_password(self):
        password_hash = hash_password("correct horse battery staple")

        self.assertTrue(verify_password("correct horse battery staple", password_hash))
        self.assertFalse(verify_password("incorrect password", password_hash))

    def test_session_token_requires_valid_signature_and_active_teacher(self):
        token = create_session_token("teacher1", now=1000)
        with patch("src.auth.load_teachers", return_value={"teacher1": "hash"}):
            self.assertEqual(get_teacher_from_token(token, now=1001), "teacher1")
            self.assertIsNone(get_teacher_from_token(token + "tampered", now=1001))
            self.assertIsNone(
                get_teacher_from_token(token, now=1000 + SESSION_TTL_SECONDS)
            )

        with patch("src.auth.load_teachers", return_value={}):
            self.assertIsNone(
                get_teacher_from_token(
                    create_session_token("removed_teacher", now=1000), now=1001
                )
            )

    def test_mutation_requests_require_teacher_cookie(self):
        request = Request(
            {
                "type": "http",
                "method": "POST",
                "path": "/activities/Chess%20Club/signup",
                "headers": [],
                "query_string": b"",
            }
        )

        with self.assertRaises(HTTPException) as error:
            require_teacher(request)

        self.assertEqual(error.exception.status_code, 401)

    def test_teacher_cookie_is_read_from_request(self):
        token = create_session_token("teacher1", now=1000)
        request = Request(
            {
                "type": "http",
                "method": "POST",
                "path": "/",
                "headers": [(b"cookie", f"{SESSION_COOKIE}={token}".encode())],
                "query_string": b"",
            }
        )
        with (
            patch("src.auth.load_teachers", return_value={"teacher1": "hash"}),
            patch("src.auth.time.time", return_value=1001),
        ):
            self.assertEqual(require_teacher(request), "teacher1")

    def test_signup_and_unregister_routes_require_teacher(self):
        protected_routes = {
            (route.path, method)
            for route in app.routes
            if hasattr(route, "dependant")
            for method in route.methods
            if any(
                dependency.call is require_teacher
                for dependency in route.dependant.dependencies
            )
        }

        self.assertIn(("/activities/{activity_name}/signup", "POST"), protected_routes)
        self.assertIn(
            ("/activities/{activity_name}/unregister", "DELETE"), protected_routes
        )

    def test_activity_list_remains_public(self):
        activity_route = next(
            route for route in app.routes if getattr(route, "path", None) == "/activities"
        )

        self.assertFalse(
            any(
                dependency.call is require_teacher
                for dependency in activity_route.dependant.dependencies
            )
        )

    def test_successful_login_sets_http_only_session_cookie(self):
        request = Request(
            {
                "type": "http",
                "method": "POST",
                "scheme": "https",
                "path": "/auth/login",
                "headers": [],
                "query_string": b"",
            }
        )
        response = Response()

        with (
            patch("src.app.authenticate_teacher", return_value=True),
            patch("src.app.create_session_token", return_value="signed-token"),
        ):
            login_teacher(
                TeacherCredentials(username="teacher1", password="secret"),
                request,
                response,
            )

        cookie = response.headers["set-cookie"]
        self.assertIn(f"{SESSION_COOKIE}=signed-token", cookie)
        self.assertIn("httponly", cookie.lower())
        self.assertIn("secure", cookie.lower())


if __name__ == "__main__":
    unittest.main()
