import unittest
import json
import os
from app import app, DATA_FILE, USERS_FILE, load_data, save_data, load_users, save_users
from werkzeug.security import generate_password_hash

class FlaskAppTests(unittest.TestCase):

    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        
        # Backup original data
        self.original_data = []
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r') as f:
                self.original_data = json.load(f)
                
        self.original_users = []
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, 'r') as f:
                self.original_users = json.load(f)
                
        # Initialize with test data
        self.test_data = [
            {"id": 1, "title": "Test Task 1", "description": "Desc 1", "status": "Pending"}
        ]
        save_data(self.test_data)
        
        self.test_users = [
            {"id": 1, "username": "testuser", "email": "test@test.com", "password": generate_password_hash("password")}
        ]
        save_users(self.test_users)

    def tearDown(self):
        save_data(self.original_data)
        save_users(self.original_users)

    def login(self):
        return self.app.post('/login', data=dict(
            action='login',
            login_username='testuser',
            login_password='password'
        ), follow_redirects=True)

    def test_home_page(self):
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Get Started', response.data)

    def test_login(self):
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Dashboard', response.data) # Should redirect to dashboard

    def test_protected_dashboard(self):
        # Should redirect to login without session
        response = self.app.get('/dashboard')
        self.assertEqual(response.status_code, 302)
        
        # Should work with session
        self.login()
        response = self.app.get('/dashboard')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Task 1', response.data)

    def test_add_item(self):
        self.login()
        response = self.app.post('/add', data=dict(
            title="New Test Task",
            description="New Desc",
            status="In Progress"
        ), follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'New Test Task', response.data)

    def test_search(self):
        self.login()
        response = self.app.get('/search?q=Test Task 1')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Task 1', response.data)

if __name__ == '__main__':
    unittest.main()
