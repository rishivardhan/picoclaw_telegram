#!/usr/bin/env python
"""
Security test script to verify all fixes are working correctly.
Run this to validate the bot's security measures.
"""

import os
import sys
from pathlib import Path
from src.bot.security import (
    sanitize_relative_path, resolve_within_workspace, validate_exe_exists
)

def test_null_byte_rejection():
    print("Test 1: Null byte rejection...", end=" ")
    try:
        sanitize_relative_path("file\x00.txt")
        print("FAIL - null bytes accepted")
        return False
    except ValueError as e:
        if "Null bytes" in str(e):
            print("PASS")
            return True
        print(f"FAIL - wrong error: {e}")
        return False

def test_hidden_file_rejection():
    print("Test 2: Hidden file rejection (.env)...", end=" ")
    try:
        sanitize_relative_path(".env")
        print("FAIL - .env accepted")
        return False
    except ValueError as e:
        if "not allowed" in str(e):
            print("PASS")
            return True
        print(f"FAIL - wrong error: {e}")
        return False

def test_git_directory_rejection():
    print("Test 3: Hidden directory rejection (.git)...", end=" ")
    try:
        sanitize_relative_path(".git/config")
        print("FAIL - .git accepted")
        return False
    except ValueError as e:
        if "not allowed" in str(e):
            print("PASS")
            return True
        print(f"FAIL - wrong error: {e}")
        return False

def test_dot_aws_rejection():
    print("Test 4: AWS credentials rejection (.aws)...", end=" ")
    try:
        sanitize_relative_path(".aws/credentials")
        print("FAIL - .aws accepted")
        return False
    except ValueError as e:
        if "not allowed" in str(e):
            print("PASS")
            return True
        print(f"FAIL - wrong error: {e}")
        return False

def test_path_traversal_rejection():
    print("Test 5: Path traversal rejection (..)...", end=" ")
    try:
        sanitize_relative_path("../../../etc/passwd")
        print("FAIL - traversal accepted")
        return False
    except ValueError as e:
        if "traversal" in str(e) or "not allowed" in str(e):
            print("PASS")
            return True
        print(f"FAIL - wrong error: {e}")
        return False

def test_unc_rejection():
    print("Test 6: UNC path rejection...", end=" ")
    try:
        sanitize_relative_path("\\\\server\\share")
        print("FAIL - UNC accepted")
        return False
    except ValueError as e:
        if "UNC" in str(e):
            print("PASS")
            return True
        print(f"FAIL - wrong error: {e}")
        return False

def test_drive_letter_rejection():
    print("Test 7: Drive letter rejection...", end=" ")
    try:
        sanitize_relative_path("C:\\windows\\system32")
        print("FAIL - drive letter accepted")
        return False
    except ValueError as e:
        if "Absolute" in str(e) or "Drive" in str(e):
            print("PASS")
            return True
        print(f"FAIL - wrong error: {e}")
        return False

def test_valid_paths():
    print("Test 8: Valid paths acceptance...", end=" ")
    try:
        assert sanitize_relative_path("hello.py") == Path("hello.py")
        assert sanitize_relative_path("src/main.py") == Path("src/main.py")
        assert sanitize_relative_path("data/file.json") == Path("data/file.json")
        print("PASS")
        return True
    except Exception as e:
        print(f"FAIL - {e}")
        return False

def test_resolve_within_workspace():
    print("Test 9: Workspace containment...", end=" ")
    try:
        workspace = Path("d:/test_workspace")
        rel = Path("subdir/file.txt")
        result = resolve_within_workspace(workspace, rel)
        # Verify it has the subdir and file components
        assert "subdir" in str(result) and "file.txt" in str(result)
        print("PASS")
        return True
    except Exception as e:
        print(f"FAIL - {e}")
        return False

def test_resolve_traversal_denied():
    print("Test 10: Resolve denies traversal...", end=" ")
    try:
        workspace = Path("d:/test_workspace")
        resolve_within_workspace(workspace, Path("../../outside"))
        print("FAIL - traversal not blocked")
        return False
    except ValueError as e:
        if "traversal" in str(e) or "outside" in str(e):
            print("PASS")
            return True
        print(f"FAIL - wrong error: {e}")
        return False

def main():
    print("=" * 60)
    print("ClawBot Security Verification Tests")
    print("=" * 60)
    
    tests = [
        test_null_byte_rejection,
        test_hidden_file_rejection,
        test_git_directory_rejection,
        test_dot_aws_rejection,
        test_path_traversal_rejection,
        test_unc_rejection,
        test_drive_letter_rejection,
        test_valid_paths,
        test_resolve_within_workspace,
        test_resolve_traversal_denied,
    ]
    
    results = [test() for test in tests]
    
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} passed")
    
    if passed == total:
        print("✅ All security tests PASSED!")
        return 0
    else:
        print(f"❌ {total - passed} test(s) FAILED")
        return 1

if __name__ == "__main__":
    sys.exit(main())
