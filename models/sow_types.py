"""
Source of Wealth Type Models.

This module defines Pydantic models for all 11 Source of Wealth types
as specified in the knowledge_base/sow_schema.json.

Each model includes:
- All required fields for that SOW type
- Optional fields that may be extracted
- Field descriptions for documentation
- Validators where appropriate
"""

from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any, Optional, Type, Union

from pydantic import BaseModel, Field, field_validator


class SOWType(str, Enum):
    """Enumeration of all 11 Source of Wealth types."""
    
    EMPLOYMENT_INCOME = "employment_income"
    BUSINESS_INCOME = "business_income"
    BUSINESS_DIVIDENDS = "business_dividends"
    SALE_OF_BUSINESS = "sale_of_business"
    SALE_OF_ASSET = "sale_of_asset"
    SALE_OF_PROPERTY = "sale_of_property"
    INHERITANCE = "inheritance"
    GIFT = "gift"
    DIVORCE_SETTLEMENT = "divorce_settlement"
    LOTTERY_WINNINGS = "lottery_winnings"
    INSURANCE_PAYOUT = "insurance_payout"


class BaseSOWModel(BaseModel):
    """Base model for all Source of Wealth types."""
    
    class Config:
        """Pydantic configuration."""
        
        extra = "allow"  # Allow additional fields for flexibility
        str_strip_whitespace = True


class EmploymentIncome(BaseSOWModel):
    """
    Employment Income Source of Wealth.
    
    Required fields:
    - employer_name
    - job_title
    - employment_start_date
    - employment_end_date
    - annual_compensation
    - country_of_employment
    
    Links to test cases:
    - training_data/case_01_employment_simple (simple)
    - training_data/case_03_employment_property_combined (medium)
    - training_data/case_07_hnw_multiple_sources (complex)
    """
    
    employer_name: Optional[str] = Field(
        default=None,
        description="Name of the employer organization"
    )
    job_title: Optional[str] = Field(
        default=None,
        description="Job title or position held"
    )
    employment_start_date: Optional[str] = Field(
        default=None,
        description="Start date of employment (ISO format or descriptive)"
    )
    employment_end_date: Optional[str] = Field(
        default=None,
        description="End date of employment, or 'present' if current"
    )
    annual_compensation: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Annual salary/compensation amount"
    )
    country_of_employment: Optional[str] = Field(
        default=None,
        description="Country where employment is based"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "employer_name",
            "job_title",
            "employment_start_date",
            "employment_end_date",
            "annual_compensation",
            "country_of_employment",
        ]


class BusinessIncome(BaseSOWModel):
    """
    Business Income Source of Wealth.
    
    Required fields:
    - business_name
    - nature_of_business
    - ownership_percentage
    - annual_income_from_business
    - ownership_start_date
    - how_business_acquired
    
    Links to test cases:
    - training_data/case_05_business_income_dividends (medium)
    - training_data/case_08_joint_account_multiple_holders (complex)
    """
    
    business_name: Optional[str] = Field(
        default=None,
        description="Name of the business entity"
    )
    nature_of_business: Optional[str] = Field(
        default=None,
        description="Industry or type of business operations"
    )
    ownership_percentage: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Percentage of ownership in the business"
    )
    annual_income_from_business: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Annual income derived from the business"
    )
    ownership_start_date: Optional[str] = Field(
        default=None,
        description="Date when ownership began"
    )
    how_business_acquired: Optional[str] = Field(
        default=None,
        description="Method of acquiring business ownership (founded, purchased, inherited, etc.)"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "business_name",
            "nature_of_business",
            "ownership_percentage",
            "annual_income_from_business",
            "ownership_start_date",
            "how_business_acquired",
        ]


class BusinessDividends(BaseSOWModel):
    """
    Business Dividends Source of Wealth.
    
    Required fields:
    - company_name
    - shareholding_percentage
    - dividend_amount
    - period_received
    - how_shares_acquired
    
    Links to test cases:
    - training_data/case_05_business_income_dividends (medium)
    - training_data/case_09_inherited_business_dividends (complex)
    """
    
    company_name: Optional[str] = Field(
        default=None,
        description="Name of the company paying dividends"
    )
    shareholding_percentage: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Percentage of shares held in the company"
    )
    dividend_amount: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Amount of dividends received"
    )
    period_received: Optional[str] = Field(
        default=None,
        description="Time period for dividend payment (annual, quarterly, etc.)"
    )
    how_shares_acquired: Optional[str] = Field(
        default=None,
        description="Method of acquiring shares (purchased, inherited, gifted, etc.)"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "company_name",
            "shareholding_percentage",
            "dividend_amount",
            "period_received",
            "how_shares_acquired",
        ]


class SaleOfBusiness(BaseSOWModel):
    """
    Sale of Business Source of Wealth.
    
    Required fields:
    - business_name
    - nature_of_business
    - ownership_percentage_sold
    - sale_date
    - sale_proceeds
    - buyer_identity
    - how_business_originally_acquired
    
    Links to test cases:
    - training_data/case_07_hnw_multiple_sources (complex)
    - holdout_data/case_15_business_sale_earnout (edge_case)
    """
    
    business_name: Optional[str] = Field(
        default=None,
        description="Name of the business sold"
    )
    nature_of_business: Optional[str] = Field(
        default=None,
        description="Industry or type of business operations"
    )
    ownership_percentage_sold: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Percentage of ownership that was sold"
    )
    sale_date: Optional[str] = Field(
        default=None,
        description="Date when the sale was completed"
    )
    sale_proceeds: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Total proceeds received from the sale"
    )
    buyer_identity: Optional[str] = Field(
        default=None,
        description="Identity of the buyer (individual, company, PE firm, etc.)"
    )
    how_business_originally_acquired: Optional[str] = Field(
        default=None,
        description="How the business was originally acquired (founded, purchased, inherited, etc.)"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "business_name",
            "nature_of_business",
            "ownership_percentage_sold",
            "sale_date",
            "sale_proceeds",
            "buyer_identity",
            "how_business_originally_acquired",
        ]


class SaleOfAsset(BaseSOWModel):
    """
    Sale of Asset Source of Wealth.
    
    Required fields:
    - asset_description
    - original_acquisition_method
    - original_acquisition_date
    - sale_date
    - sale_proceeds
    - buyer_identity
    
    Links to test cases:
    - holdout_data/case_11_vague_incomplete (edge_case)
    """
    
    asset_description: Optional[str] = Field(
        default=None,
        description="Description of the asset sold (art, vehicles, collectibles, etc.)"
    )
    original_acquisition_method: Optional[str] = Field(
        default=None,
        description="How the asset was originally acquired"
    )
    original_acquisition_date: Optional[str] = Field(
        default=None,
        description="Date when the asset was originally acquired"
    )
    sale_date: Optional[str] = Field(
        default=None,
        description="Date when the asset was sold"
    )
    sale_proceeds: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Proceeds received from the sale"
    )
    buyer_identity: Optional[str] = Field(
        default=None,
        description="Identity of the buyer"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "asset_description",
            "original_acquisition_method",
            "original_acquisition_date",
            "sale_date",
            "sale_proceeds",
            "buyer_identity",
        ]


class SaleOfProperty(BaseSOWModel):
    """
    Sale of Property Source of Wealth.
    
    Required fields:
    - property_address
    - property_type
    - original_acquisition_method
    - original_acquisition_date
    - original_purchase_price
    - sale_date
    - sale_proceeds
    
    Links to test cases:
    - training_data/case_02_property_sale_simple (simple)
    - training_data/case_03_employment_property_combined (medium)
    - training_data/case_07_hnw_multiple_sources (complex)
    - holdout_data/case_12_divorce_property_chain (edge_case)
    """
    
    property_address: Optional[str] = Field(
        default=None,
        description="Full address of the property"
    )
    property_type: Optional[str] = Field(
        default=None,
        description="Type of property (residential, commercial, land, etc.)"
    )
    original_acquisition_method: Optional[str] = Field(
        default=None,
        description="How the property was originally acquired"
    )
    original_acquisition_date: Optional[str] = Field(
        default=None,
        description="Date when the property was originally acquired"
    )
    original_purchase_price: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Original purchase price of the property"
    )
    sale_date: Optional[str] = Field(
        default=None,
        description="Date when the property was sold"
    )
    sale_proceeds: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Proceeds received from the sale"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "property_address",
            "property_type",
            "original_acquisition_method",
            "original_acquisition_date",
            "original_purchase_price",
            "sale_date",
            "sale_proceeds",
        ]


class Inheritance(BaseSOWModel):
    """
    Inheritance Source of Wealth.
    
    Required fields:
    - deceased_name
    - relationship_to_deceased
    - date_of_death
    - amount_inherited
    - nature_of_inherited_assets
    - original_source_of_deceased_wealth
    
    Note: This SOW type requires tracing the source chain to understand
    how the deceased accumulated their wealth.
    
    Links to test cases:
    - training_data/case_04_inheritance_incomplete (medium)
    - training_data/case_07_hnw_multiple_sources (complex)
    - training_data/case_09_inherited_business_dividends (complex)
    - holdout_data/case_14_insurance_inheritance_overlap (edge_case)
    """
    
    deceased_name: Optional[str] = Field(
        default=None,
        description="Name of the deceased person"
    )
    relationship_to_deceased: Optional[str] = Field(
        default=None,
        description="Relationship to the deceased (parent, spouse, grandparent, etc.)"
    )
    date_of_death: Optional[str] = Field(
        default=None,
        description="Date of death of the deceased"
    )
    amount_inherited: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Total value of inheritance received"
    )
    nature_of_inherited_assets: Optional[str] = Field(
        default=None,
        description="Description of what was inherited (cash, property, business, etc.)"
    )
    original_source_of_deceased_wealth: Optional[str] = Field(
        default=None,
        description="How the deceased originally accumulated their wealth"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "deceased_name",
            "relationship_to_deceased",
            "date_of_death",
            "amount_inherited",
            "nature_of_inherited_assets",
            "original_source_of_deceased_wealth",
        ]


class Gift(BaseSOWModel):
    """
    Gift Source of Wealth.
    
    Required fields:
    - donor_name
    - relationship_to_donor
    - gift_date
    - gift_value
    - donor_source_of_wealth
    - reason_for_gift
    
    Note: This SOW type requires tracing the source chain to understand
    how the donor accumulated their wealth.
    
    Links to test cases:
    - training_data/case_06_multi_generational_gift (complex)
    - holdout_data/case_11_vague_incomplete (edge_case)
    - holdout_data/case_13_lottery_gift_chain (edge_case)
    - holdout_data/case_15_business_sale_earnout (edge_case)
    """
    
    donor_name: Optional[str] = Field(
        default=None,
        description="Name of the person who gave the gift"
    )
    relationship_to_donor: Optional[str] = Field(
        default=None,
        description="Relationship to the donor (parent, grandparent, friend, etc.)"
    )
    gift_date: Optional[str] = Field(
        default=None,
        description="Date when the gift was received"
    )
    gift_value: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Value of the gift received"
    )
    donor_source_of_wealth: Optional[str] = Field(
        default=None,
        description="How the donor accumulated their wealth"
    )
    reason_for_gift: Optional[str] = Field(
        default=None,
        description="Reason or occasion for the gift"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "donor_name",
            "relationship_to_donor",
            "gift_date",
            "gift_value",
            "donor_source_of_wealth",
            "reason_for_gift",
        ]


class DivorceSettlement(BaseSOWModel):
    """
    Divorce Settlement Source of Wealth.
    
    Required fields:
    - former_spouse_name
    - settlement_date
    - settlement_amount
    - court_jurisdiction
    - duration_of_marriage
    
    Links to test cases:
    - holdout_data/case_12_divorce_property_chain (edge_case)
    """
    
    former_spouse_name: Optional[str] = Field(
        default=None,
        description="Name of the former spouse"
    )
    settlement_date: Optional[str] = Field(
        default=None,
        description="Date when the divorce settlement was finalized"
    )
    settlement_amount: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Total amount received in the settlement"
    )
    court_jurisdiction: Optional[str] = Field(
        default=None,
        description="Jurisdiction where the divorce was processed"
    )
    duration_of_marriage: Optional[str] = Field(
        default=None,
        description="How long the marriage lasted"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "former_spouse_name",
            "settlement_date",
            "settlement_amount",
            "court_jurisdiction",
            "duration_of_marriage",
        ]


class LotteryWinnings(BaseSOWModel):
    """
    Lottery Winnings Source of Wealth.
    
    Required fields:
    - lottery_name
    - win_date
    - gross_amount_won
    - country_of_win
    
    Links to test cases:
    - holdout_data/case_13_lottery_gift_chain (edge_case)
    """
    
    lottery_name: Optional[str] = Field(
        default=None,
        description="Name of the lottery"
    )
    win_date: Optional[str] = Field(
        default=None,
        description="Date when the lottery was won"
    )
    gross_amount_won: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Gross amount won before taxes"
    )
    country_of_win: Optional[str] = Field(
        default=None,
        description="Country where the lottery was won"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "lottery_name",
            "win_date",
            "gross_amount_won",
            "country_of_win",
        ]


class InsurancePayout(BaseSOWModel):
    """
    Insurance Payout Source of Wealth.
    
    Required fields:
    - insurance_provider
    - policy_type
    - claim_event_description
    - payout_date
    - payout_amount
    
    Links to test cases:
    - holdout_data/case_14_insurance_inheritance_overlap (edge_case)
    """
    
    insurance_provider: Optional[str] = Field(
        default=None,
        description="Name of the insurance company"
    )
    policy_type: Optional[str] = Field(
        default=None,
        description="Type of insurance policy (life, property, health, etc.)"
    )
    claim_event_description: Optional[str] = Field(
        default=None,
        description="Description of the event that triggered the claim"
    )
    payout_date: Optional[str] = Field(
        default=None,
        description="Date when the payout was received"
    )
    payout_amount: Optional[Union[Decimal, float, int]] = Field(
        default=None,
        description="Amount received from the insurance payout"
    )
    
    @classmethod
    def required_fields(cls) -> list[str]:
        """Return list of required fields for this SOW type."""
        return [
            "insurance_provider",
            "policy_type",
            "claim_event_description",
            "payout_date",
            "payout_amount",
        ]


# Type alias for any SOW model
SOWModel = Union[
    EmploymentIncome,
    BusinessIncome,
    BusinessDividends,
    SaleOfBusiness,
    SaleOfAsset,
    SaleOfProperty,
    Inheritance,
    Gift,
    DivorceSettlement,
    LotteryWinnings,
    InsurancePayout,
]

# Mapping from SOW type to model class
SOW_TYPE_TO_MODEL: dict[SOWType, Type[BaseSOWModel]] = {
    SOWType.EMPLOYMENT_INCOME: EmploymentIncome,
    SOWType.BUSINESS_INCOME: BusinessIncome,
    SOWType.BUSINESS_DIVIDENDS: BusinessDividends,
    SOWType.SALE_OF_BUSINESS: SaleOfBusiness,
    SOWType.SALE_OF_ASSET: SaleOfAsset,
    SOWType.SALE_OF_PROPERTY: SaleOfProperty,
    SOWType.INHERITANCE: Inheritance,
    SOWType.GIFT: Gift,
    SOWType.DIVORCE_SETTLEMENT: DivorceSettlement,
    SOWType.LOTTERY_WINNINGS: LotteryWinnings,
    SOWType.INSURANCE_PAYOUT: InsurancePayout,
}


def get_sow_model(sow_type: Union[SOWType, str]) -> Type[BaseSOWModel]:
    """
    Get the Pydantic model class for a given SOW type.
    
    Args:
        sow_type: The SOW type as enum or string
        
    Returns:
        The corresponding Pydantic model class
        
    Raises:
        ValueError: If the SOW type is not recognized
    """
    if isinstance(sow_type, str):
        try:
            sow_type = SOWType(sow_type)
        except ValueError:
            raise ValueError(f"Unknown SOW type: {sow_type}")
    
    return SOW_TYPE_TO_MODEL[sow_type]


def get_required_fields(sow_type: Union[SOWType, str]) -> list[str]:
    """
    Get the list of required fields for a given SOW type.
    
    Args:
        sow_type: The SOW type as enum or string
        
    Returns:
        List of required field names
    """
    model = get_sow_model(sow_type)
    return model.required_fields()
