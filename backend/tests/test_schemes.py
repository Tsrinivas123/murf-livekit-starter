import pytest
import sys
import os

# Ensure the backend/src directory is in python path so we can import from it
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import schemes

def test_find_scheme_by_name():
    # Direct matches
    assert schemes.find_scheme_by_name("pmjdy") == "pmjdy"
    assert schemes.find_scheme_by_name("apy") == "apy"
    assert schemes.find_scheme_by_name("ssy") == "ssy"
    assert schemes.find_scheme_by_name("pmsby") == "pmsby"
    assert schemes.find_scheme_by_name("pmjjby") == "pmjjby"

    # Fuzzy matches / aliases
    assert schemes.find_scheme_by_name("PM Jan Dhan Yojana") == "pmjdy"
    assert schemes.find_scheme_by_name("Atal Pension Scheme") == "apy"
    assert schemes.find_scheme_by_name("Sukanya Samriddhi") == "ssy"
    assert schemes.find_scheme_by_name("Suraksha Bima Yojana") == "pmsby"
    assert schemes.find_scheme_by_name("Jeevan Jyoti Bima") == "pmjjby"
    assert schemes.find_scheme_by_name("girl child scheme") == "ssy"
    assert schemes.find_scheme_by_name("accidental insurance") == "pmsby"
    assert schemes.find_scheme_by_name("life insurance") == "pmjjby"

    # Invalid names
    assert schemes.find_scheme_by_name("Random Scheme") is None
    assert schemes.find_scheme_by_name("") is None
    assert schemes.find_scheme_by_name(None) is None


def test_check_eligibility_apy_success():
    user_data = {
        "age": 25,
        "is_taxpayer": False
    }
    result = schemes.check_eligibility("apy", user_data)
    assert result["status"] == "eligible"
    assert "Atal Pension" in result["scheme_name_en"]
    assert "Aadhaar Card" in result["documents_en"]
    assert result["data_as_of"] == "August 2026"


def test_check_eligibility_apy_ineligible_age():
    # Too young
    user_data_young = {
        "age": 16,
        "is_taxpayer": False
    }
    res1 = schemes.check_eligibility("apy", user_data_young)
    assert res1["status"] == "ineligible"
    assert any("Age must be at least 18" in reason for reason in res1["reasons_en"])

    # Too old
    user_data_old = {
        "age": 42,
        "is_taxpayer": False
    }
    res2 = schemes.check_eligibility("apy", user_data_old)
    assert res2["status"] == "ineligible"
    assert any("Age must be at most 40" in reason for reason in res2["reasons_en"])


def test_check_eligibility_apy_ineligible_taxpayer():
    user_data = {
        "age": 30,
        "is_taxpayer": True
    }
    result = schemes.check_eligibility("apy", user_data)
    assert result["status"] == "ineligible"
    assert any("Income tax payers are not eligible" in reason for reason in result["reasons_en"])


def test_check_eligibility_apy_missing_info():
    # Age missing
    user_data = {
        "is_taxpayer": False
    }
    result = schemes.check_eligibility("apy", user_data)
    assert result["status"] == "needs_more_info"
    assert "age" in result["missing_fields"]

    # Both missing
    result2 = schemes.check_eligibility("apy", {})
    assert result2["status"] == "needs_more_info"
    assert "age" in result2["missing_fields"]
    assert "is_taxpayer" in result2["missing_fields"]


def test_check_eligibility_ssy():
    # Eligible girl child under 10
    user_data = {
        "age": 6,
        "gender": "female"
    }
    result = schemes.check_eligibility("ssy", user_data)
    assert result["status"] == "eligible"
    assert "Birth Certificate of the girl child" in result["documents_en"]

    # Ineligible male child
    user_data_male = {
        "age": 6,
        "gender": "male"
    }
    result2 = schemes.check_eligibility("ssy", user_data_male)
    assert result2["status"] == "ineligible"
    assert any("only for female candidates" in reason.lower() for reason in result2["reasons_en"])

    # Ineligible female child over 10
    user_data_old = {
        "age": 12,
        "gender": "female"
    }
    result3 = schemes.check_eligibility("ssy", user_data_old)
    assert result3["status"] == "ineligible"
    assert any("must be at most 10" in reason for reason in result3["reasons_en"])


def test_check_eligibility_pmjdy():
    # Eligible caller
    user_data = {
        "age": 35,
        "has_other_savings_account": False
    }
    result = schemes.check_eligibility("pmjdy", user_data)
    assert result["status"] == "eligible"

    # Ineligible caller with active savings account
    user_data_has_savings = {
        "age": 35,
        "has_other_savings_account": True
    }
    result2 = schemes.check_eligibility("pmjdy", user_data_has_savings)
    assert result2["status"] == "ineligible"
    assert any("other bank account" in reason for reason in result2["reasons_en"])


def test_check_eligibility_pmsby_and_pmjjby():
    # PMSBY eligible
    user_data_pmsby = {
        "age": 65,
        "has_bank_account": True
    }
    res_pmsby = schemes.check_eligibility("pmsby", user_data_pmsby)
    assert res_pmsby["status"] == "eligible"

    # PMSBY ineligible bank account
    user_data_pmsby_nobank = {
        "age": 65,
        "has_bank_account": False
    }
    res_pmsby_nobank = schemes.check_eligibility("pmsby", user_data_pmsby_nobank)
    assert res_pmsby_nobank["status"] == "ineligible"

    # PMJJBY eligible
    user_data_pmjjby = {
        "age": 45,
        "has_bank_account": True
    }
    res_pmjjby = schemes.check_eligibility("pmjjby", user_data_pmjjby)
    assert res_pmjjby["status"] == "eligible"

    # PMJJBY ineligible age (max age 50)
    user_data_pmjjby_old = {
        "age": 52,
        "has_bank_account": True
    }
    res_pmjjby_old = schemes.check_eligibility("pmjjby", user_data_pmjjby_old)
    assert res_pmjjby_old["status"] == "ineligible"
    assert any("must be at most 50" in reason for reason in res_pmjjby_old["reasons_en"])


def test_invalid_scheme_and_invalid_data():
    # Non-existent scheme
    res = schemes.check_eligibility("invalid_scheme", {})
    assert res["status"] == "error"
    assert "was not found" in res["message_en"]

    # Invalid age casting
    res2 = schemes.check_eligibility("apy", {"age": "not_a_number", "is_taxpayer": False})
    assert res2["status"] == "error"
    assert "Invalid age format" in res2["message_en"]
