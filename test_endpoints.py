#!/usr/bin/env python3
"""
WhatsApp Voice Call Bot - Comprehensive Endpoint Testing
Tests all Twilio integration endpoints and functionality
"""

import asyncio
import aiohttp
import json
import time
import sys
from typing import Dict, List, Any
from urllib.parse import urlencode

# Colors for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

class EndpointTester:
    """
    Comprehensive endpoint testing for the WhatsApp Voice Bot
    """
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        self.session = None
        self.test_results = []
        self.test_call_id = "test_call_" + str(int(time.time()))
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def print_header(self, text: str):
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}{text.center(60)}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.END}")
    
    def print_test(self, test_name: str):
        print(f"\n{Colors.BLUE}🧪 Testing: {Colors.WHITE}{test_name}{Colors.END}")
    
    def print_success(self, message: str):
        print(f"{Colors.GREEN}✅ {message}{Colors.END}")
    
    def print_failure(self, message: str):
        print(f"{Colors.RED}❌ {message}{Colors.END}")
    
    def print_info(self, message: str):
        print(f"{Colors.YELLOW}ℹ️  {message}{Colors.END}")
    
    async def test_endpoint(self, method: str, path: str, data: Dict = None, 
                          expected_status: int = 200, test_name: str = None) -> Dict:
        """
        Test a single endpoint
        """
        if not test_name:
            test_name = f"{method} {path}"
        
        self.print_test(test_name)
        
        try:
            url = f"{self.base_url}{path}"
            
            if method.upper() == 'GET':
                async with self.session.get(url) as response:
                    result = await self._process_response(response, expected_status, test_name)
            elif method.upper() == 'POST':
                if path.startswith('/twilio/'):
                    # Twilio webhooks expect form data
                    headers = {'Content-Type': 'application/x-www-form-urlencoded'}
                    form_data = urlencode(data) if data else ""
                    async with self.session.post(url, data=form_data, headers=headers) as response:
                        result = await self._process_response(response, expected_status, test_name)
                else:
                    # JSON API endpoints
                    headers = {'Content-Type': 'application/json'}
                    async with self.session.post(url, json=data, headers=headers) as response:
                        result = await self._process_response(response, expected_status, test_name)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            return result
            
        except Exception as e:
            self.print_failure(f"Test failed with exception: {str(e)}")
            result = {
                'test_name': test_name,
                'success': False,
                'error': str(e),
                'status_code': None,
                'response_time': 0
            }
            self.test_results.append(result)
            return result
    
    async def _process_response(self, response, expected_status: int, test_name: str) -> Dict:
        """
        Process HTTP response and validate
        """
        start_time = time.time()
        status_code = response.status
        response_time = (time.time() - start_time) * 1000
        
        try:
            if response.headers.get('content-type', '').startswith('application/json'):
                response_data = await response.json()
            elif response.headers.get('content-type', '').startswith('application/xml'):
                response_data = await response.text()
            else:
                response_data = await response.text()
        except:
            response_data = await response.text()
        
        success = status_code == expected_status
        
        if success:
            self.print_success(f"Status: {status_code}, Time: {response_time:.1f}ms")
        else:
            self.print_failure(f"Expected status {expected_status}, got {status_code}")
        
        result = {
            'test_name': test_name,
            'success': success,
            'status_code': status_code,
            'response_time': response_time,
            'response_data': response_data
        }
        
        self.test_results.append(result)
        return result
    
    async def run_all_tests(self):
        """
        Run comprehensive test suite
        """
        self.print_header("WHATSAPP VOICE CALL BOT - ENDPOINT TESTS")
        
        # Basic health checks
        await self._test_basic_endpoints()
        
        # Twilio webhook endpoints
        await self._test_twilio_webhooks()
        
        # Monitoring and management endpoints
        await self._test_monitoring_endpoints()
        
        # Service information endpoints
        await self._test_service_endpoints()
        
        # Error handling tests
        await self._test_error_handling()
        
        # Performance tests
        await self._test_performance()
        
        # Generate final report
        await self._generate_test_report()
    
    async def _test_basic_endpoints(self):
        """
        Test basic service endpoints
        """
        self.print_header("BASIC SERVICE ENDPOINTS")
        
        # Root endpoint
        await self.test_endpoint('GET', '/', test_name="Service Status")
        
        # Health check
        await self.test_endpoint('GET', '/health', test_name="Health Check")
        
        # Test endpoint
        await self.test_endpoint('GET', '/test', test_name="Test Information")
    
    async def _test_twilio_webhooks(self):
        """
        Test Twilio webhook endpoints
        """
        self.print_header("TWILIO WEBHOOK ENDPOINTS")
        
        # Incoming call webhook
        call_data = {
            'CallSid': self.test_call_id,
            'From': 'whatsapp:+1234567890',
            'To': 'whatsapp:+14155238886',
            'CallStatus': 'ringing'
        }
        await self.test_endpoint('POST', '/twilio/voice', data=call_data, 
                                test_name="Incoming Call Webhook")
        
        # Speech input webhook
        speech_data = {
            'CallSid': self.test_call_id,
            'SpeechResult': 'Hello I need help with my account',
            'Confidence': '0.95'
        }
        await self.test_endpoint('POST', '/twilio/speech', data=speech_data,
                                test_name="Speech Input Webhook")
        
        # Call status webhook
        status_data = {
            'CallSid': self.test_call_id,
            'CallStatus': 'completed',
            'CallDuration': '45',
            'From': 'whatsapp:+1234567890',
            'To': 'whatsapp:+14155238886'
        }
        await self.test_endpoint('POST', '/twilio/status', data=status_data,
                                test_name="Call Status Webhook")
    
    async def _test_monitoring_endpoints(self):
        """
        Test monitoring and management endpoints
        """
        self.print_header("MONITORING & MANAGEMENT ENDPOINTS")
        
        # Active calls
        await self.test_endpoint('GET', '/calls', test_name="Active Calls List")
        
        # Specific call info
        await self.test_endpoint('GET', f'/calls/{self.test_call_id}', 
                                test_name="Call Details")
        
        # Call AI responses
        await self.test_endpoint('GET', f'/calls/{self.test_call_id}/ai-responses',
                                test_name="Call AI Responses")
        
        # Call conversation
        await self.test_endpoint('GET', f'/calls/{self.test_call_id}/conversation',
                                test_name="Call Conversation")
        
        # Twilio service info
        await self.test_endpoint('GET', '/twilio/info', test_name="Twilio Service Info")
    
    async def _test_service_endpoints(self):
        """
        Test service information endpoints
        """
        self.print_header("SERVICE INFORMATION ENDPOINTS")
        
        # Test various scenarios for speech webhook
        test_scenarios = [
            {
                'speech': 'What are your business hours',
                'expected_keywords': ['hours', 'Monday', 'Friday']
            },
            {
                'speech': 'I want to check my balance',
                'expected_keywords': ['balance', 'account', 'verification']
            },
            {
                'speech': 'Transfer me to support',
                'expected_keywords': ['support', 'connect', 'transfer']
            },
            {
                'speech': 'Goodbye',
                'expected_keywords': ['goodbye', 'thank', 'day']
            }
        ]
        
        for i, scenario in enumerate(test_scenarios):
            speech_data = {
                'CallSid': f"{self.test_call_id}_scenario_{i}",
                'SpeechResult': scenario['speech'],
                'Confidence': '0.9'
            }
            result = await self.test_endpoint('POST', '/twilio/speech', data=speech_data,
                                            test_name=f"AI Response Test: {scenario['speech']}")
            
            if result['success'] and isinstance(result['response_data'], str):
                response_lower = result['response_data'].lower()
                keyword_found = any(keyword.lower() in response_lower for keyword in scenario['expected_keywords'])
                if keyword_found:
                    self.print_success(f"AI response contains expected keywords")
                else:
                    self.print_info(f"AI response may not contain expected keywords: {scenario['expected_keywords']}")
    
    async def _test_error_handling(self):
        """
        Test error handling scenarios
        """
        self.print_header("ERROR HANDLING TESTS")
        
        # Missing parameters
        await self.test_endpoint('POST', '/twilio/voice', data={}, 
                                expected_status=200, test_name="Missing Call Parameters")
        
        # Invalid call ID
        await self.test_endpoint('GET', '/calls/invalid_call_id', 
                                expected_status=404, test_name="Invalid Call ID")
        
        # Malformed speech data
        bad_speech_data = {
            'CallSid': 'malformed_call',
            'SpeechResult': '',  # Empty speech
            'Confidence': 'invalid'  # Non-numeric confidence
        }
        await self.test_endpoint('POST', '/twilio/speech', data=bad_speech_data,
                                expected_status=200, test_name="Malformed Speech Data")
    
    async def _test_performance(self):
        """
        Test performance characteristics
        """
        self.print_header("PERFORMANCE TESTS")
        
        # Concurrent requests test
        self.print_test("Concurrent Health Checks")
        
        concurrent_tasks = []
        for i in range(5):
            task = self.test_endpoint('GET', '/health', test_name=f"Concurrent Health Check {i+1}")
            concurrent_tasks.append(task)
        
        results = await asyncio.gather(*concurrent_tasks, return_exceptions=True)
        successful_concurrent = sum(1 for r in results if isinstance(r, dict) and r.get('success'))
        self.print_info(f"Concurrent requests: {successful_concurrent}/{len(concurrent_tasks)} successful")
        
        # Response time analysis
        response_times = [r.get('response_time', 0) for r in self.test_results if r.get('response_time')]
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)
            min_response_time = min(response_times)
            
            self.print_info(f"Response times - Avg: {avg_response_time:.1f}ms, "
                          f"Max: {max_response_time:.1f}ms, Min: {min_response_time:.1f}ms")
    
    async def _generate_test_report(self):
        """
        Generate comprehensive test report
        """
        self.print_header("TEST RESULTS SUMMARY")
        
        total_tests = len(self.test_results)
        successful_tests = sum(1 for r in self.test_results if r['success'])
        failed_tests = total_tests - successful_tests
        
        success_rate = (successful_tests / total_tests * 100) if total_tests > 0 else 0
        
        print(f"\n{Colors.BOLD}📊 Overall Results:{Colors.END}")
        print(f"   Total Tests: {total_tests}")
        print(f"   {Colors.GREEN}Successful: {successful_tests}{Colors.END}")
        print(f"   {Colors.RED}Failed: {failed_tests}{Colors.END}")
        print(f"   Success Rate: {success_rate:.1f}%")
        
        if failed_tests > 0:
            print(f"\n{Colors.RED}{Colors.BOLD}❌ Failed Tests:{Colors.END}")
            for result in self.test_results:
                if not result['success']:
                    print(f"   - {result['test_name']}: {result.get('error', 'Unknown error')}")
        
        # Performance summary
        response_times = [r.get('response_time', 0) for r in self.test_results if r.get('response_time')]
        if response_times:
            avg_time = sum(response_times) / len(response_times)
            print(f"\n{Colors.BOLD}⚡ Performance Summary:{Colors.END}")
            print(f"   Average Response Time: {avg_time:.1f}ms")
            print(f"   Fastest Response: {min(response_times):.1f}ms")
            print(f"   Slowest Response: {max(response_times):.1f}ms")
        
        # Service validation
        print(f"\n{Colors.BOLD}🔍 Service Validation:{Colors.END}")
        
        basic_endpoints_ok = any(r['test_name'] == 'Health Check' and r['success'] for r in self.test_results)
        twilio_webhooks_ok = any('Webhook' in r['test_name'] and r['success'] for r in self.test_results)
        monitoring_ok = any('Active Calls List' in r['test_name'] and r['success'] for r in self.test_results)
        ai_responses_ok = any('AI Response Test' in r['test_name'] and r['success'] for r in self.test_results)
        
        print(f"   Basic Endpoints: {'✅' if basic_endpoints_ok else '❌'}")
        print(f"   Twilio Webhooks: {'✅' if twilio_webhooks_ok else '❌'}")
        print(f"   Monitoring APIs: {'✅' if monitoring_ok else '❌'}")
        print(f"   AI Processing: {'✅' if ai_responses_ok else '❌'}")
        
        # Final verdict
        if success_rate >= 95:
            print(f"\n{Colors.GREEN}{Colors.BOLD}🎉 EXCELLENT! Service is fully operational.{Colors.END}")
        elif success_rate >= 85:
            print(f"\n{Colors.YELLOW}{Colors.BOLD}⚠️  GOOD. Minor issues detected but service is functional.{Colors.END}")
        elif success_rate >= 70:
            print(f"\n{Colors.RED}{Colors.BOLD}🚨 WARNING. Significant issues detected.{Colors.END}")
        else:
            print(f"\n{Colors.RED}{Colors.BOLD}💥 CRITICAL. Service has major problems.{Colors.END}")
        
        print(f"\n{Colors.CYAN}📝 Test completed at {time.strftime('%Y-%m-%d %H:%M:%S')}{Colors.END}")

async def main():
    """
    Main test runner
    """
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
    else:
        base_url = "http://localhost:8000"
    
    print(f"{Colors.BOLD}{Colors.PURPLE}WhatsApp Voice Call Bot - Endpoint Testing{Colors.END}")
    print(f"Testing server: {base_url}")
    
    async with EndpointTester(base_url) as tester:
        await tester.run_all_tests()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Test interrupted by user{Colors.END}")
    except Exception as e:
        print(f"\n{Colors.RED}Test failed with error: {str(e)}{Colors.END}")
        sys.exit(1)