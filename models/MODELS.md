# Models Package

## 📋 Objective

Define and validate all data structures used in the SOW extraction system using Pydantic models. This package provides type-safe, validated schemas for input parsing, output generation, and confidence scoring.

## 📁 Files

| File | Purpose |
|------|---------|
| [sow_types.py](sow_types.py) | Pydantic models for all 11 Source of Wealth types |
| [output_schema.py](output_schema.py) | Output JSON schema models for extraction results |
| [confidence.py](confidence.py) | Per-field confidence scoring models |

---

## 🎯 SOW Types (`sow_types.py`)

### Objective
Define validated Pydantic models for each of the 11 Source of Wealth types as specified in [knowledge_base/sow_schema.json](../knowledge_base/sow_schema.json).

### Standards Checklist

- [ ] All 11 SOW types implemented as Pydantic models
- [ ] Each model includes all required fields from schema
- [ ] Fields use appropriate types (str, Decimal, Optional, etc.)
- [ ] Field descriptions documented for each field
- [ ] `required_fields()` class method returns field list
- [ ] Type hints on all functions and methods
- [ ] Docstrings with links to relevant test cases

### SOW Types Reference

| Type | Required Fields | Test Cases |
|------|----------------|------------|
| `employment_income` | employer_name, job_title, employment_start_date, employment_end_date, annual_compensation, country_of_employment | [case_01](../training_data/case_01_employment_simple), [case_03](../training_data/case_03_employment_property_combined) |
| `business_income` | business_name, nature_of_business, ownership_percentage, annual_income_from_business, ownership_start_date, how_business_acquired | [case_05](../training_data/case_05_business_income_dividends), [case_08](../training_data/case_08_joint_account_multiple_holders) |
| `business_dividends` | company_name, shareholding_percentage, dividend_amount, period_received, how_shares_acquired | [case_05](../training_data/case_05_business_income_dividends), [case_09](../training_data/case_09_inherited_business_dividends) |
| `sale_of_business` | business_name, nature_of_business, ownership_percentage_sold, sale_date, sale_proceeds, buyer_identity, how_business_originally_acquired | [case_07](../training_data/case_07_hnw_multiple_sources), [case_15](../holdout_data/case_15_business_sale_earnout) |
| `sale_of_asset` | asset_description, original_acquisition_method, original_acquisition_date, sale_date, sale_proceeds, buyer_identity | [case_11](../holdout_data/case_11_vague_incomplete) |
| `sale_of_property` | property_address, property_type, original_acquisition_method, original_acquisition_date, original_purchase_price, sale_date, sale_proceeds | [case_02](../training_data/case_02_property_sale_simple), [case_12](../holdout_data/case_12_divorce_property_chain) |
| `inheritance` | deceased_name, relationship_to_deceased, date_of_death, amount_inherited, nature_of_inherited_assets, original_source_of_deceased_wealth | [case_04](../training_data/case_04_inheritance_incomplete), [case_09](../training_data/case_09_inherited_business_dividends) |
| `gift` | donor_name, relationship_to_donor, gift_date, gift_value, donor_source_of_wealth, reason_for_gift | [case_06](../training_data/case_06_multi_generational_gift), [case_13](../holdout_data/case_13_lottery_gift_chain) |
| `divorce_settlement` | former_spouse_name, settlement_date, settlement_amount, court_jurisdiction, duration_of_marriage | [case_12](../holdout_data/case_12_divorce_property_chain) |
| `lottery_winnings` | lottery_name, win_date, gross_amount_won, country_of_win | [case_13](../holdout_data/case_13_lottery_gift_chain) |
| `insurance_payout` | insurance_provider, policy_type, claim_event_description, payout_date, payout_amount | [case_14](../holdout_data/case_14_insurance_inheritance_overlap) |

---

## 📤 Output Schema (`output_schema.py`)

### Objective
Define the complete output JSON structure that matches the expected format in [expected_output.json](../training_data/case_01_employment_simple/expected_output.json) files.

### Standards Checklist

- [ ] `Metadata` model with case_id, account_holder, currency, net_worth
- [ ] `AccountHolder` model with name, type, holders (for joint)
- [ ] `MissingField` model with field_name, reason, partially_answered
- [ ] `SourceOfWealth` model with all extraction fields
- [ ] `Summary` model with aggregated statistics
- [ ] `ExtractionOutput` as the main output container
- [ ] `calculate_summary()` method computes stats automatically
- [ ] `to_json_dict()` method for JSON serialization
- [ ] Proper handling of Decimal to float conversion

### Output Structure

```json
{
  "metadata": {
    "case_id": "string",
    "case_name": "string",
    "complexity": "simple|medium|complex|edge_case",
    "account_holder": {
      "name": "string",
      "type": "individual|joint"
    },
    "total_stated_net_worth": 0,
    "currency": "GBP"
  },
  "sources_of_wealth": [
    {
      "source_type": "employment_income",
      "source_id": "SOW_001",
      "description": "...",
      "extracted_fields": {},
      "missing_fields": [],
      "completeness_score": 0.0
    }
  ],
  "summary": {
    "total_sources_identified": 0,
    "fully_complete_sources": 0,
    "sources_with_missing_fields": 0,
    "overall_completeness_score": 0.0
  },
  "recommended_follow_up_questions": []
}
```

---

## 🎯 Confidence Scoring (`confidence.py`)

### Objective
Provide per-field confidence scoring to indicate extraction certainty, enabling users to identify fields that may need verification.

### Standards Checklist

- [ ] `ConfidenceLevel` enum: HIGH, MEDIUM, LOW, UNCERTAIN
- [ ] Score ranges defined: HIGH (0.8-1.0), MEDIUM (0.5-0.79), LOW (0.2-0.49), UNCERTAIN (0.0-0.19)
- [ ] `FieldConfidence` model with value, score, evidence, reasoning
- [ ] `SourceConfidence` model aggregating field confidences
- [ ] `ExtractionConfidence` model for overall extraction
- [ ] Methods to calculate weighted averages
- [ ] Methods to filter by confidence level
- [ ] Factory methods for easy creation

### Confidence Levels

| Level | Score Range | Description |
|-------|-------------|-------------|
| HIGH | 0.8 - 1.0 | Clear, explicit statement in the text |
| MEDIUM | 0.5 - 0.79 | Inferred from context or partial information |
| LOW | 0.2 - 0.49 | Uncertain, multiple interpretations possible |
| UNCERTAIN | 0.0 - 0.19 | Unable to determine with reasonable confidence |

---

## 🔗 Dependencies

```python
# Required packages
pydantic>=2.0.0
```

---

## 🧪 Related Tests

| Test File | Coverage |
|-----------|----------|
| [tests/test_models.py](../tests/test_models.py) | All model validation and serialization |

---

## 📊 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     models/                                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────────┐    ┌─────────────────┐                 │
│  │   sow_types.py  │    │ output_schema.py│                 │
│  ├─────────────────┤    ├─────────────────┤                 │
│  │ EmploymentIncome│    │ Metadata        │                 │
│  │ BusinessIncome  │───▶│ SourceOfWealth  │                 │
│  │ Inheritance     │    │ Summary         │                 │
│  │ Gift            │    │ ExtractionOutput│                 │
│  │ ... (11 types)  │    └─────────────────┘                 │
│  └─────────────────┘            │                           │
│           │                     │                           │
│           ▼                     ▼                           │
│  ┌─────────────────────────────────────────┐                │
│  │           confidence.py                  │                │
│  ├─────────────────────────────────────────┤                │
│  │ ConfidenceLevel (HIGH/MEDIUM/LOW/UNCERTAIN)              │
│  │ FieldConfidence (per-field scores)       │                │
│  │ SourceConfidence (per-source aggregate)  │                │
│  │ ExtractionConfidence (overall)           │                │
│  └─────────────────────────────────────────┘                │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```
