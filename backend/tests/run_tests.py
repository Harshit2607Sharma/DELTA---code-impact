import unittest
import os
import sys

def main():
    # Get the directory of this script
    tests_dir = os.path.dirname(os.path.abspath(__file__))

    # Add the parent directory of `blarify` to the Python path
    project_root = os.path.abspath(os.path.join(tests_dir, os.pardir))
    sys.path.insert(0, project_root)

    # Discover all test cases in the tests directory
    test_suite = unittest.defaultTestLoader.discover(start_dir=tests_dir, pattern="test_*.py")

    # Run the test suite
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)

    # Exit with an appropriate status code
    if not result.wasSuccessful():
        exit(1)

if __name__ == "__main__":
    main()


