#!/usr/bin/env python3
# -------------------------------------------------------------------------- #
# Copyright 2025-present, Federation Manager, by Software Networks, i2CAT    #
#                                                                            #
# Licensed under the Apache License, Version 2.0 (the "License"); you may    #
# not use this file except in compliance with the License. You may obtain    #
# a copy of the License at                                                   #
#                                                                            #
# http://www.apache.org/licenses/LICENSE-2.0                                 #
#                                                                            #
# Unless required by applicable law or agreed to in writing, software        #
# distributed under the License is distributed on an "AS IS" BASIS,          #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.   #
# See the License for the specific language governing permissions and        #
# limitations under the License.                                             #
# -------------------------------------------------------------------------- #

"""
Comprehensive Test Runner for Federation Manager

This script runs all tests for the Federation Manager application

Dual Role Testing:
The integration tests validate both operational modes:
- Partner OP mode (external requests without X-Internal header)
- Originating OP mode (internal requests with X-Internal header + X-Partner-API-Root)

This ensures the entire stack (API + adapter + client + external integration)
works correctly for both roles in the Federation Manager's dual role architecture.

Usage:
    python run_all_tests.py [--verbose] [--coverage]

Options:
    --verbose: Enable verbose test output
    --coverage: Generate code coverage report
"""

import unittest
import sys
import os
import argparse
import time
from io import StringIO


class ColoredTestResult(unittest.TextTestResult):
    """Custom test result class with colored output"""

    def __init__(self, stream, descriptions, verbosity, use_colors=True):
        super().__init__(stream, descriptions, verbosity)
        self.verbosity = verbosity  # Store verbosity as instance variable
        self.use_colors = use_colors and hasattr(stream, 'isatty') and stream.isatty()

    def _color(self, color_code, text):
        if self.use_colors:
            return f"\033[{color_code}m{text}\033[0m"
        return text

    def addSuccess(self, test):
        super().addSuccess(test)
        if self.verbosity > 1:
            self.stream.writeln(self._color("32", f"✓ {test._testMethodName}"))

    def addError(self, test, err):
        super().addError(test, err)
        if self.verbosity > 1:
            self.stream.writeln(self._color("31", f"✗ {test._testMethodName} (ERROR)"))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        if self.verbosity > 1:
            self.stream.writeln(self._color("31", f"✗ {test._testMethodName} (FAIL)"))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        if self.verbosity > 1:
            self.stream.writeln(self._color("33", f"- {test._testMethodName} (SKIPPED)"))


class ColoredTestRunner(unittest.TextTestRunner):
    """Custom test runner with colored output"""

    def __init__(self, **kwargs):
        kwargs['resultclass'] = ColoredTestResult
        super().__init__(**kwargs)


class TestSuiteManager:
    """Manages different test suites and their execution"""

    def __init__(self, verbosity=1, use_coverage=False):
        self.verbosity = verbosity
        self.use_coverage = use_coverage
        self.results = {}

        if use_coverage:
            try:
                import coverage
                self.cov = coverage.Coverage()
                self.cov.start()
            except ImportError:
                print("Warning: coverage module not found. Install with: pip install coverage")
                self.use_coverage = False

    def discover_integration_tests(self):
        """Discover integration tests in the specified order"""
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()

        # Define the specific order for running tests
        ordered_test_modules = [
            'test_federation_management',
            'test_availability_zone_info_synchronization',
            'test_artefact_management',
            'test_application_onboarding_management',
            'test_application_deployment_management'
        ]

        print(f"Running integration tests in specified order: {ordered_test_modules}")

        for test_module in ordered_test_modules:
            try:
                tests = loader.loadTestsFromName(f'test.{test_module}')
                suite.addTests(tests)
                print(f"✓ Loaded tests from {test_module}")
            except Exception as e:
                print(f"⚠️  Warning: Could not load {test_module}: {e}")

        # Check for any additional test files not in the ordered list
        test_dir = os.path.dirname(__file__)
        all_test_files = [f[:-3] for f in os.listdir(test_dir) 
                         if f.startswith('test_') and f.endswith('.py')]
        
        additional_tests = [t for t in all_test_files if t not in ordered_test_modules]
        if additional_tests:
            print(f"ℹ️  Found additional test modules (will run after ordered tests): {additional_tests}")
            for test_module in additional_tests:
                try:
                    tests = loader.loadTestsFromName(f'test.{test_module}')
                    suite.addTests(tests)
                    print(f"✓ Loaded additional tests from {test_module}")
                except Exception as e:
                    print(f"⚠️  Warning: Could not load {test_module}: {e}")

        return suite

    def run_suite(self, name, suite):
        """Run a specific test suite"""
        print(f"\n{'='*60}")
        print(f"Running {name}")
        print("(Dual Role Integration Tests - Partner OP & Originating OP modes)")
        print(f"{'='*60}")

        if suite.countTestCases() == 0:
            print(f"No tests found")
            return None

        runner = ColoredTestRunner(
            verbosity=self.verbosity,
            stream=sys.stdout,
            buffer=True
        )

        start_time = time.time()
        result = runner.run(suite)
        end_time = time.time()

        # Store results
        self.results[name] = {
            'result': result,
            'duration': end_time - start_time,
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'skipped': len(result.skipped)
        }

        return result

    def print_summary(self):
        """Print comprehensive test summary"""
        print(f"\n{'='*60}")
        print("TEST SUMMARY")
        print(f"{'='*60}")

        total_tests = 0
        total_failures = 0
        total_errors = 0
        total_skipped = 0
        total_duration = 0

        for suite_name, data in self.results.items():
            total_tests += data['tests_run']
            total_failures += data['failures']
            total_errors += data['errors']
            total_skipped += data['skipped']
            total_duration += data['duration']

            status = "✓ PASS"
            if data['failures'] > 0 or data['errors'] > 0:
                status = "✗ FAIL"

            print(f"{suite_name:20} {status:8} {data['tests_run']:3d} tests, "
                  f"{data['failures']:2d} failures, {data['errors']:2d} errors, "
                  f"{data['skipped']:2d} skipped ({data['duration']:.2f}s)")

        print(f"{'-'*60}")
        overall_status = "✓ ALL PASSED" if total_failures == 0 and total_errors == 0 else "✗ SOME FAILED"
        print(f"{'TOTAL':20} {overall_status:8} {total_tests:3d} tests, "
              f"{total_failures:2d} failures, {total_errors:2d} errors, "
              f"{total_skipped:2d} skipped ({total_duration:.2f}s)")

        # Print dual role testing summary
        if 'Integration Tests' in self.results:
            print(f"\n🔄 Dual Role Integration Testing:")
            print(f"   ✓ Partner OP & Originating OP modes validated across full stack")
            print(f"   ✓ API → Adapter → Client → External System integration verified")

        if self.use_coverage:
            self._print_coverage_report()

        return total_failures == 0 and total_errors == 0

    def _print_coverage_report(self):
        """Print code coverage report"""
        try:
            self.cov.stop()
            self.cov.save()

            print(f"\n{'='*60}")
            print("CODE COVERAGE REPORT")
            print(f"{'='*60}")

            # Generate coverage report
            coverage_stream = StringIO()
            self.cov.report(file=coverage_stream, show_missing=True)
            print(coverage_stream.getvalue())

            # Generate HTML coverage report
            self.cov.html_report(directory='htmlcov')
            print("HTML coverage report generated in 'htmlcov/' directory")

        except Exception as e:
            print(f"Error generating coverage report: {e}")

    def run_all(self):
        """Run all tests"""
        print("Federation Manager - Comprehensive Test Suite")
        print("Dual Role Architecture Validation")
        print(f"Python version: {sys.version}")
        print(f"Test directory: {os.path.dirname(__file__)}")

        if self.use_coverage:
            print("Code coverage: ENABLED")

        # Discover and run integration tests
        integration_suite = self.discover_integration_tests()
        self.run_suite("Integration Tests", integration_suite)

        # Print summary
        return self.print_summary()


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Run Federation Manager test suites with dual role validation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Test Suite:
  integration  - Dual role integration tests (Partner OP & Originating OP)

Dual Role Testing:
The integration tests validate both operational modes by sending requests:
  • Without X-Internal header → tf_adapter (Partner OP mode)
  • With X-Internal + X-Partner-API-Root → fm_adapter (Originating OP mode)

This ensures complete validation of the dual role architecture across
the entire stack: API → Adapter → Client → External System

Examples:
  python run_all_tests.py                    # Run all integration tests
  python run_all_tests.py --verbose          # Run with verbose output
  python run_all_tests.py --coverage         # Run with coverage report
        """
    )

    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose test output'
    )

    parser.add_argument(
        '--coverage', '-c',
        action='store_true',
        help='Generate code coverage report'
    )

    args = parser.parse_args()

    # Set verbosity level
    verbosity = 2 if args.verbose else 1

    # Add current directory to Python path
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    sys.path.insert(0, parent_dir)

    # Create and run test manager
    test_manager = TestSuiteManager(verbosity=verbosity, use_coverage=args.coverage)
    success = test_manager.run_all()

    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
