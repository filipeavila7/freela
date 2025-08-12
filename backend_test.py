import requests
import sys
import json
from datetime import datetime

class ECommerceAPITester:
    def __init__(self, base_url="https://modern-ecommerce-4.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.sample_product_id = None
        self.sample_cart_item_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, params=params)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, list) and len(response_data) > 0:
                        print(f"   Response: Found {len(response_data)} items")
                    elif isinstance(response_data, dict):
                        print(f"   Response keys: {list(response_data.keys())}")
                except:
                    print(f"   Response: {response.text[:100]}...")
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")

            return success, response.json() if response.text and response.status_code < 500 else {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_initialize_data(self):
        """Initialize sample data"""
        success, response = self.run_test(
            "Initialize Sample Data",
            "POST",
            "initialize",
            200
        )
        return success

    def test_get_products(self):
        """Test getting all products"""
        success, response = self.run_test(
            "Get All Products",
            "GET",
            "products",
            200
        )
        if success and response and len(response) > 0:
            self.sample_product_id = response[0]['id']
            print(f"   Stored sample product ID: {self.sample_product_id}")
        return success

    def test_get_product_by_id(self):
        """Test getting a specific product"""
        if not self.sample_product_id:
            print("❌ Skipping - No sample product ID available")
            return False
            
        success, response = self.run_test(
            "Get Product by ID",
            "GET",
            f"products/{self.sample_product_id}",
            200
        )
        return success

    def test_get_featured_products(self):
        """Test getting featured products"""
        success, response = self.run_test(
            "Get Featured Products",
            "GET",
            "products",
            200,
            params={"featured": True}
        )
        return success

    def test_search_products(self):
        """Test product search"""
        success, response = self.run_test(
            "Search Products",
            "GET",
            "products",
            200,
            params={"search": "Escova"}
        )
        return success

    def test_filter_products_by_category(self):
        """Test filtering products by category"""
        success, response = self.run_test(
            "Filter Products by Category",
            "GET",
            "products",
            200,
            params={"category": "Eletrônicos"}
        )
        return success

    def test_filter_products_by_price(self):
        """Test filtering products by price range"""
        success, response = self.run_test(
            "Filter Products by Price Range",
            "GET",
            "products",
            200,
            params={"min_price": 50, "max_price": 200}
        )
        return success

    def test_get_categories(self):
        """Test getting product categories"""
        success, response = self.run_test(
            "Get Categories",
            "GET",
            "categories",
            200
        )
        return success

    def test_get_empty_cart(self):
        """Test getting empty cart"""
        success, response = self.run_test(
            "Get Empty Cart",
            "GET",
            "cart",
            200
        )
        return success

    def test_add_to_cart(self):
        """Test adding item to cart"""
        if not self.sample_product_id:
            print("❌ Skipping - No sample product ID available")
            return False
            
        success, response = self.run_test(
            "Add Item to Cart",
            "POST",
            "cart",
            200,
            data={"product_id": self.sample_product_id, "quantity": 2}
        )
        if success and response and 'id' in response:
            self.sample_cart_item_id = response['id']
            print(f"   Stored sample cart item ID: {self.sample_cart_item_id}")
        return success

    def test_get_cart_with_items(self):
        """Test getting cart with items"""
        success, response = self.run_test(
            "Get Cart with Items",
            "GET",
            "cart",
            200
        )
        return success

    def test_update_cart_item(self):
        """Test updating cart item quantity"""
        if not self.sample_cart_item_id:
            print("❌ Skipping - No sample cart item ID available")
            return False
            
        success, response = self.run_test(
            "Update Cart Item Quantity",
            "PUT",
            f"cart/{self.sample_cart_item_id}",
            200,
            params={"quantity": 3}
        )
        return success

    def test_create_order(self):
        """Test creating an order"""
        order_data = {
            "customer_name": "João Silva",
            "customer_email": "joao@example.com",
            "customer_phone": "(11) 99999-9999",
            "customer_address": "Rua das Flores, 123, São Paulo, SP",
            "items": [
                {
                    "product_id": self.sample_product_id or "test-id",
                    "product_name": "Test Product",
                    "quantity": 1,
                    "price": 99.99
                }
            ],
            "total_amount": 99.99
        }
        
        success, response = self.run_test(
            "Create Order",
            "POST",
            "orders",
            200,
            data=order_data
        )
        return success

    def test_get_orders(self):
        """Test getting all orders"""
        success, response = self.run_test(
            "Get All Orders",
            "GET",
            "orders",
            200
        )
        return success

    def test_admin_login_success(self):
        """Test successful admin login"""
        success, response = self.run_test(
            "Admin Login (Success)",
            "POST",
            "admin/login",
            200,
            data={"username": "admin", "password": "admin123"}
        )
        return success

    def test_admin_login_failure(self):
        """Test failed admin login"""
        success, response = self.run_test(
            "Admin Login (Failure)",
            "POST",
            "admin/login",
            401,
            data={"username": "wrong", "password": "wrong"}
        )
        return success

    def test_create_product(self):
        """Test creating a new product"""
        product_data = {
            "name": "Test Product",
            "description": "A test product for API testing",
            "price": 29.99,
            "category": "Test",
            "image_url": "https://via.placeholder.com/300",
            "featured": False,
            "stock": 10,
            "rating": 4.0
        }
        
        success, response = self.run_test(
            "Create New Product",
            "POST",
            "products",
            200,
            data=product_data
        )
        return success

    def test_delete_cart_item(self):
        """Test removing item from cart"""
        if not self.sample_cart_item_id:
            print("❌ Skipping - No sample cart item ID available")
            return False
            
        success, response = self.run_test(
            "Remove Item from Cart",
            "DELETE",
            f"cart/{self.sample_cart_item_id}",
            200
        )
        return success

    def test_clear_cart(self):
        """Test clearing entire cart"""
        success, response = self.run_test(
            "Clear Cart",
            "DELETE",
            "cart",
            200
        )
        return success

def main():
    print("🚀 Starting E-Commerce API Testing...")
    print("=" * 60)
    
    tester = ECommerceAPITester()
    
    # Test sequence
    test_functions = [
        # Data initialization
        tester.test_initialize_data,
        
        # Product tests
        tester.test_get_products,
        tester.test_get_product_by_id,
        tester.test_get_featured_products,
        tester.test_search_products,
        tester.test_filter_products_by_category,
        tester.test_filter_products_by_price,
        tester.test_get_categories,
        tester.test_create_product,
        
        # Cart tests
        tester.test_get_empty_cart,
        tester.test_add_to_cart,
        tester.test_get_cart_with_items,
        tester.test_update_cart_item,
        
        # Order tests
        tester.test_create_order,
        tester.test_get_orders,
        
        # Admin tests
        tester.test_admin_login_success,
        tester.test_admin_login_failure,
        
        # Cleanup tests
        tester.test_delete_cart_item,
        tester.test_clear_cart,
    ]
    
    # Run all tests
    for test_func in test_functions:
        try:
            test_func()
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
    
    # Print results
    print("\n" + "=" * 60)
    print(f"📊 TEST RESULTS:")
    print(f"   Tests Run: {tester.tests_run}")
    print(f"   Tests Passed: {tester.tests_passed}")
    print(f"   Tests Failed: {tester.tests_run - tester.tests_passed}")
    print(f"   Success Rate: {(tester.tests_passed/tester.tests_run*100):.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    sys.exit(main())