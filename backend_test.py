#!/usr/bin/env python3
"""
Comprehensive Backend Testing for Healer Marah E-commerce Platform
Tests authentication, cart management, Stripe checkout, and orders functionality
"""

import asyncio
import aiohttp
import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional

# Configuration
BASE_URL = "https://oysterhealth.preview.emergentagent.com/api"
TEST_USER_EMAIL = "testuser@healermarah.com"
TEST_USER_PASSWORD = "SecurePass123!"
TEST_USER_NAME = "Test User"

class BackendTester:
    def __init__(self):
        self.session = None
        self.auth_token = None
        self.user_data = None
        self.verification_token = None
        self.cart_data = None
        self.checkout_session_id = None
        self.order_id = None
        self.test_results = []
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def log_result(self, test_name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        result = {
            "test": test_name,
            "status": status,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "response_data": response_data
        }
        self.test_results.append(result)
        print(f"{status} {test_name}")
        if details:
            print(f"    Details: {details}")
        if not success and response_data:
            print(f"    Response: {response_data}")
        print()
    
    async def make_request(self, method: str, endpoint: str, data: Dict = None, headers: Dict = None) -> tuple:
        """Make HTTP request and return (success, response_data, status_code)"""
        url = f"{BASE_URL}{endpoint}"
        request_headers = {"Content-Type": "application/json"}
        
        if headers:
            request_headers.update(headers)
            
        if self.auth_token and "Authorization" not in request_headers:
            request_headers["Authorization"] = f"Bearer {self.auth_token}"
        
        try:
            async with self.session.request(
                method, 
                url, 
                json=data if data else None,
                headers=request_headers
            ) as response:
                try:
                    response_data = await response.json()
                except:
                    response_data = await response.text()
                
                return response.status < 400, response_data, response.status
        except Exception as e:
            return False, str(e), 0
    
    async def test_user_registration(self):
        """Test user registration endpoint"""
        print("🔐 Testing User Registration...")
        
        # Generate unique email for this test run
        unique_email = f"test_{uuid.uuid4().hex[:8]}@healermarah.com"
        
        registration_data = {
            "email": unique_email,
            "password": TEST_USER_PASSWORD,
            "name": TEST_USER_NAME
        }
        
        success, response, status_code = await self.make_request("POST", "/auth/register", registration_data)
        
        if success and status_code == 200:
            if "token" in response and "user" in response:
                self.auth_token = response["token"]
                self.user_data = response["user"]
                # Update test email to the one we actually used
                global TEST_USER_EMAIL
                TEST_USER_EMAIL = unique_email
                self.log_result(
                    "User Registration", 
                    True, 
                    f"User registered successfully with email: {unique_email}",
                    response
                )
                return True
            else:
                self.log_result("User Registration", False, "Missing token or user data in response", response)
        else:
            self.log_result("User Registration", False, f"Registration failed with status {status_code}", response)
        
        return False
    
    async def test_user_login(self):
        """Test user login endpoint"""
        print("🔑 Testing User Login...")
        
        login_data = {
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        }
        
        success, response, status_code = await self.make_request("POST", "/auth/login", login_data)
        
        if success and status_code == 200:
            if "token" in response and "user" in response:
                self.auth_token = response["token"]
                self.user_data = response["user"]
                self.log_result(
                    "User Login", 
                    True, 
                    f"Login successful for user: {response['user']['email']}",
                    response
                )
                return True
            else:
                self.log_result("User Login", False, "Missing token or user data in response", response)
        else:
            self.log_result("User Login", False, f"Login failed with status {status_code}", response)
        
        return False
    
    async def test_protected_endpoint(self):
        """Test protected endpoint with Bearer token"""
        print("🛡️ Testing Protected Endpoint (/auth/me)...")
        
        if not self.auth_token:
            self.log_result("Protected Endpoint", False, "No auth token available")
            return False
        
        success, response, status_code = await self.make_request("GET", "/auth/me")
        
        if success and status_code == 200:
            if "email" in response and response["email"] == TEST_USER_EMAIL:
                self.log_result(
                    "Protected Endpoint", 
                    True, 
                    f"Successfully accessed protected endpoint for user: {response['email']}",
                    response
                )
                return True
            else:
                self.log_result("Protected Endpoint", False, "Invalid user data returned", response)
        else:
            self.log_result("Protected Endpoint", False, f"Protected endpoint failed with status {status_code}", response)
        
        return False
    
    async def test_email_verification(self):
        """Test email verification endpoint"""
        print("📧 Testing Email Verification...")
        
        # Since we can't get the actual verification token from email,
        # we'll test with a dummy token to verify the endpoint exists and handles invalid tokens
        dummy_token = "dummy_verification_token"
        
        success, response, status_code = await self.make_request("POST", f"/auth/verify-email?token={dummy_token}")
        
        # We expect this to fail with 400 (invalid token), which means the endpoint is working
        if status_code == 400 and "Invalid verification token" in str(response):
            self.log_result(
                "Email Verification Endpoint", 
                True, 
                "Email verification endpoint is working (correctly rejected invalid token)",
                response
            )
            return True
        else:
            self.log_result("Email Verification Endpoint", False, f"Unexpected response with status {status_code}", response)
        
        return False
    
    async def test_add_to_cart(self):
        """Test adding product to cart"""
        print("🛒 Testing Add to Cart...")
        
        if not self.auth_token:
            self.log_result("Add to Cart", False, "No auth token available")
            return False
        
        # Use a product from the seeded data
        cart_item = {
            "product_id": "sac-sg",
            "product_name": "SAC-SG",
            "size": "125ml",
            "price": 89.99,
            "quantity": 2,
            "image_url": "https://images.unsplash.com/photo-1647943746660-1640133068d5?w=500"
        }
        
        success, response, status_code = await self.make_request("POST", "/cart", cart_item)
        
        if success and status_code == 200:
            if "cart" in response and "items" in response["cart"]:
                self.cart_data = response["cart"]
                self.log_result(
                    "Add to Cart", 
                    True, 
                    f"Successfully added {cart_item['quantity']} x {cart_item['product_name']} to cart",
                    response
                )
                return True
            else:
                self.log_result("Add to Cart", False, "Invalid cart response structure", response)
        else:
            self.log_result("Add to Cart", False, f"Add to cart failed with status {status_code}", response)
        
        return False
    
    async def test_get_cart(self):
        """Test getting cart contents"""
        print("📋 Testing Get Cart...")
        
        if not self.auth_token:
            self.log_result("Get Cart", False, "No auth token available")
            return False
        
        success, response, status_code = await self.make_request("GET", "/cart")
        
        if success and status_code == 200:
            if "items" in response:
                self.cart_data = response
                item_count = len(response["items"])
                self.log_result(
                    "Get Cart", 
                    True, 
                    f"Successfully retrieved cart with {item_count} items",
                    response
                )
                return True
            else:
                self.log_result("Get Cart", False, "Invalid cart response structure", response)
        else:
            self.log_result("Get Cart", False, f"Get cart failed with status {status_code}", response)
        
        return False
    
    async def test_stripe_checkout(self):
        """Test Stripe checkout session creation"""
        print("💳 Testing Stripe Checkout Session Creation...")
        
        if not self.auth_token:
            self.log_result("Stripe Checkout", False, "No auth token available")
            return False
        
        if not self.cart_data or not self.cart_data.get("items"):
            self.log_result("Stripe Checkout", False, "No items in cart")
            return False
        
        checkout_data = {
            "success_url": "https://oysterhealth.preview.emergentagent.com/order-success?session_id={CHECKOUT_SESSION_ID}",
            "cancel_url": "https://oysterhealth.preview.emergentagent.com/checkout"
        }
        
        success, response, status_code = await self.make_request("POST", "/payments/stripe/checkout", checkout_data)
        
        if success and status_code == 200:
            if "url" in response and "session_id" in response:
                self.checkout_session_id = response["session_id"]
                self.log_result(
                    "Stripe Checkout", 
                    True, 
                    f"Successfully created checkout session: {self.checkout_session_id}",
                    {"session_id": response["session_id"], "url_present": bool(response["url"])}
                )
                return True
            else:
                self.log_result("Stripe Checkout", False, "Missing URL or session_id in response", response)
        else:
            self.log_result("Stripe Checkout", False, f"Stripe checkout failed with status {status_code}", response)
        
        return False
    
    async def test_payment_status(self):
        """Test payment status endpoint"""
        print("📊 Testing Payment Status...")
        
        if not self.checkout_session_id:
            self.log_result("Payment Status", False, "No checkout session ID available")
            return False
        
        success, response, status_code = await self.make_request("GET", f"/payments/stripe/status/{self.checkout_session_id}")
        
        if success and status_code == 200:
            if "status" in response and "payment_status" in response:
                self.log_result(
                    "Payment Status", 
                    True, 
                    f"Successfully retrieved payment status: {response['payment_status']}",
                    response
                )
                return True
            else:
                self.log_result("Payment Status", False, "Missing status fields in response", response)
        else:
            self.log_result("Payment Status", False, f"Payment status check failed with status {status_code}", response)
        
        return False
    
    async def test_get_orders(self):
        """Test getting user orders"""
        print("📦 Testing Get Orders...")
        
        if not self.auth_token:
            self.log_result("Get Orders", False, "No auth token available")
            return False
        
        success, response, status_code = await self.make_request("GET", "/orders")
        
        if success and status_code == 200:
            if isinstance(response, list):
                order_count = len(response)
                if order_count > 0:
                    self.order_id = response[0].get("id")
                self.log_result(
                    "Get Orders", 
                    True, 
                    f"Successfully retrieved {order_count} orders",
                    {"order_count": order_count}
                )
                return True
            else:
                self.log_result("Get Orders", False, "Response is not a list", response)
        else:
            self.log_result("Get Orders", False, f"Get orders failed with status {status_code}", response)
        
        return False
    
    async def test_get_specific_order(self):
        """Test getting a specific order"""
        print("📋 Testing Get Specific Order...")
        
        if not self.auth_token:
            self.log_result("Get Specific Order", False, "No auth token available")
            return False
        
        if not self.order_id:
            # Create a dummy order ID to test the endpoint
            dummy_order_id = str(uuid.uuid4())
            success, response, status_code = await self.make_request("GET", f"/orders/{dummy_order_id}")
            
            # We expect 404 for non-existent order
            if status_code == 404:
                self.log_result(
                    "Get Specific Order Endpoint", 
                    True, 
                    "Order endpoint is working (correctly returned 404 for non-existent order)",
                    response
                )
                return True
            else:
                self.log_result("Get Specific Order Endpoint", False, f"Unexpected response with status {status_code}", response)
                return False
        
        success, response, status_code = await self.make_request("GET", f"/orders/{self.order_id}")
        
        if success and status_code == 200:
            if "id" in response and response["id"] == self.order_id:
                self.log_result(
                    "Get Specific Order", 
                    True, 
                    f"Successfully retrieved order: {self.order_id}",
                    {"order_id": response["id"]}
                )
                return True
            else:
                self.log_result("Get Specific Order", False, "Invalid order data returned", response)
        else:
            self.log_result("Get Specific Order", False, f"Get specific order failed with status {status_code}", response)
        
        return False
    
    async def test_payment_transaction_storage(self):
        """Test if payment transactions are stored in database"""
        print("💾 Testing Payment Transaction Storage...")
        
        if not self.checkout_session_id:
            self.log_result("Payment Transaction Storage", False, "No checkout session ID to verify")
            return False
        
        # We can't directly access the database, but we can infer from the payment status response
        # that transactions are being stored if the status endpoint works correctly
        success, response, status_code = await self.make_request("GET", f"/payments/stripe/status/{self.checkout_session_id}")
        
        if success and status_code == 200:
            # If we get a valid response, it means the transaction was stored and retrieved
            self.log_result(
                "Payment Transaction Storage", 
                True, 
                "Payment transaction appears to be stored (status endpoint returned valid data)",
                {"session_id": self.checkout_session_id}
            )
            return True
        else:
            self.log_result("Payment Transaction Storage", False, "Could not verify transaction storage", response)
        
        return False
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "="*80)
        print("🧪 BACKEND TEST SUMMARY")
        print("="*80)
        
        passed = sum(1 for result in self.test_results if result["success"])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        print("\n📋 DETAILED RESULTS:")
        print("-" * 80)
        
        for result in self.test_results:
            print(f"{result['status']} {result['test']}")
            if result['details']:
                print(f"    {result['details']}")
        
        print("\n" + "="*80)
        
        if passed == total:
            print("🎉 ALL TESTS PASSED! Backend is working correctly.")
        else:
            print(f"⚠️  {total - passed} test(s) failed. Please review the issues above.")
        
        return passed == total

async def run_all_tests():
    """Run all backend tests"""
    print("🚀 Starting Healer Marah Backend Testing Suite")
    print("="*80)
    
    async with BackendTester() as tester:
        # Authentication Flow Tests
        await tester.test_user_registration()
        await tester.test_user_login()
        await tester.test_protected_endpoint()
        await tester.test_email_verification()
        
        # Cart Management Tests
        await tester.test_add_to_cart()
        await tester.test_get_cart()
        
        # Stripe Checkout Tests
        await tester.test_stripe_checkout()
        await tester.test_payment_status()
        await tester.test_payment_transaction_storage()
        
        # Order Tests
        await tester.test_get_orders()
        await tester.test_get_specific_order()
        
        # Print summary
        all_passed = tester.print_summary()
        
        return all_passed, tester.test_results

if __name__ == "__main__":
    try:
        success, results = asyncio.run(run_all_tests())
        exit(0 if success else 1)
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        exit(1)