"""
Specialized SOW Type Agents.

Each agent is optimized for extracting a specific type of source of wealth.
They run in parallel via the orchestrator.
"""

from langchain_core.prompts import ChatPromptTemplate

from agents.base_agent import BaseSOWAgent, CHAIN_OF_THOUGHT_TEMPLATE


class EmploymentIncomeAgent(BaseSOWAgent):
    """Agent specialized in extracting employment income sources."""
    
    def get_source_type(self) -> str:
        return "employment_income"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Employment Income")
            + """

## SPECIAL INSTRUCTIONS FOR EMPLOYMENT INCOME
- Look for: job titles, company names, salary figures, employment dates
- Trace: How did they get this job? Prior career progression?
- Verify: Is the income level consistent with the role/industry?
- Common fields: employer_name, job_title, income_amount, employment_start_date, income_currency
"""
        )


class BusinessIncomeAgent(BaseSOWAgent):
    """Agent specialized in extracting business income sources."""
    
    def get_source_type(self) -> str:
        return "business_income"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Business Income")
            + """

## SPECIAL INSTRUCTIONS FOR BUSINESS INCOME
- Look for: business name, industry, ownership percentage, revenue/profit figures
- Trace: How was the business started or acquired? Initial funding source?
- Verify: Is the income level consistent with the business type/size?
- Common fields: business_name, business_type, ownership_percentage, income_amount, income_currency
"""
        )


class BusinessDividendsAgent(BaseSOWAgent):
    """Agent specialized in extracting business dividends sources."""
    
    def get_source_type(self) -> str:
        return "business_dividends"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Business Dividends")
            + """

## SPECIAL INSTRUCTIONS FOR BUSINESS DIVIDENDS
- Look for: company name, dividend amounts, share ownership
- Trace: How did they acquire shares? Were shares inherited, purchased, or granted?
- Verify: Is dividend amount consistent with ownership and company performance?
- Common fields: company_name, dividend_amount, dividend_currency, shares_owned, ownership_percentage
"""
        )


class SaleOfBusinessAgent(BaseSOWAgent):
    """Agent specialized in extracting sale of business sources."""
    
    def get_source_type(self) -> str:
        return "sale_of_business"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Sale of Business")
            + """

## SPECIAL INSTRUCTIONS FOR SALE OF BUSINESS
- Look for: business sold, sale price, sale date, buyer
- Trace: How was the business originally acquired? If inherited, trace the inheritance chain.
- Verify: Is sale price reasonable for the business type/size?
- Common fields: business_name, sale_amount, sale_currency, sale_date, buyer_name, original_acquisition_method
"""
        )


class SaleOfAssetAgent(BaseSOWAgent):
    """Agent specialized in extracting sale of asset sources."""
    
    def get_source_type(self) -> str:
        return "sale_of_asset"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Sale of Asset")
            + """

## SPECIAL INSTRUCTIONS FOR SALE OF ASSET
- Look for: asset description, sale price, sale date
- Trace: How was the asset originally acquired? Purchase, inheritance, gift?
- Verify: Is sale price reasonable for the asset type?
- Common fields: asset_description, asset_type, sale_amount, sale_currency, sale_date, original_acquisition_method
"""
        )


class SaleOfPropertyAgent(BaseSOWAgent):
    """Agent specialized in extracting sale of property sources."""
    
    def get_source_type(self) -> str:
        return "sale_of_property"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Sale of Property")
            + """

## SPECIAL INSTRUCTIONS FOR SALE OF PROPERTY
- Look for: property address, sale price, sale date
- Trace: How was the property originally acquired? Purchase, inheritance, gift?
- Verify: Is sale price reasonable for the property location/type?
- Common fields: property_address, property_type, sale_amount, sale_currency, sale_date, original_purchase_date, original_purchase_price
"""
        )


class InheritanceAgent(BaseSOWAgent):
    """Agent specialized in extracting inheritance sources."""
    
    def get_source_type(self) -> str:
        return "inheritance"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Inheritance")
            + """

## SPECIAL INSTRUCTIONS FOR INHERITANCE (CRITICAL - REQUIRES DEEP TRACING)
- Look for: deceased's name, relationship, inheritance amount, date
- TRACE (CRITICAL): What was the ORIGINAL source of the deceased's wealth?
  - Did they earn it through employment?
  - Did they own a business?
  - Did they themselves inherit it? (trace further!)
- Verify: Is the relationship clear? Is the timeline consistent?
- Common fields: deceased_name, relationship, inheritance_amount, inheritance_currency, date_received, deceased_source_of_wealth
"""
        )


class GiftAgent(BaseSOWAgent):
    """Agent specialized in extracting gift sources."""
    
    def get_source_type(self) -> str:
        return "gift"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Gift")
            + """

## SPECIAL INSTRUCTIONS FOR GIFT (CRITICAL - REQUIRES DONOR TRACING)
- Look for: donor name, relationship, gift amount, date
- TRACE (CRITICAL): What is the DONOR'S source of wealth?
  - How did the donor accumulate wealth?
  - If the donor inherited it, trace further!
- Verify: Is the relationship clear? Is gift amount consistent with donor's known wealth?
- Common fields: donor_name, relationship, gift_amount, gift_currency, date_received, donor_source_of_wealth
"""
        )


class DivorceSettlementAgent(BaseSOWAgent):
    """Agent specialized in extracting divorce settlement sources."""
    
    def get_source_type(self) -> str:
        return "divorce_settlement"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Divorce Settlement")
            + """

## SPECIAL INSTRUCTIONS FOR DIVORCE SETTLEMENT
- Look for: settlement amount, date, former spouse
- Trace: What was the original source of marital assets?
  - Joint earnings? One spouse's business? Inherited property?
- Verify: Is settlement amount consistent with disclosed assets?
- Common fields: settlement_amount, settlement_currency, settlement_date, former_spouse_name, original_asset_source
"""
        )


class LotteryWinningsAgent(BaseSOWAgent):
    """Agent specialized in extracting lottery winnings sources."""
    
    def get_source_type(self) -> str:
        return "lottery_winnings"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Lottery Winnings")
            + """

## SPECIAL INSTRUCTIONS FOR LOTTERY WINNINGS
- Look for: lottery name/type, winning amount, date of win
- Trace: This is typically a "terminal" source (no further tracing needed)
- Verify: Is there official documentation mentioned? Was it a lump sum or annuity?
- Common fields: lottery_name, winning_amount, winning_currency, date_won, payout_type
"""
        )


class InsurancePayoutAgent(BaseSOWAgent):
    """Agent specialized in extracting insurance payout sources."""
    
    def get_source_type(self) -> str:
        return "insurance_payout"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template(
            CHAIN_OF_THOUGHT_TEMPLATE.format(source_type="Insurance Payout")
            + """

## SPECIAL INSTRUCTIONS FOR INSURANCE PAYOUT
- Look for: insurance type, payout amount, date, insurance company
- Trace: What event triggered the payout? (death, accident, property damage)
- Verify: Is payout amount consistent with policy type?
- Common fields: insurance_type, insurance_company, payout_amount, payout_currency, payout_date, triggering_event
"""
        )


# =============================================================================
# Agent Registry - Maps SOW types to their agents
# =============================================================================

AGENT_REGISTRY: dict[str, type[BaseSOWAgent]] = {
    "employment_income": EmploymentIncomeAgent,
    "business_income": BusinessIncomeAgent,
    "business_dividends": BusinessDividendsAgent,
    "sale_of_business": SaleOfBusinessAgent,
    "sale_of_asset": SaleOfAssetAgent,
    "sale_of_property": SaleOfPropertyAgent,
    "inheritance": InheritanceAgent,
    "gift": GiftAgent,
    "divorce_settlement": DivorceSettlementAgent,
    "lottery_winnings": LotteryWinningsAgent,
    "insurance_payout": InsurancePayoutAgent,
}


def get_agent_for_type(source_type: str) -> BaseSOWAgent:
    """
    Factory function to get the appropriate agent for a SOW type.
    
    Args:
        source_type: The SOW type (e.g., "employment_income")
        
    Returns:
        Instantiated agent for that type
        
    Raises:
        ValueError: If source_type is unknown
    """
    if source_type not in AGENT_REGISTRY:
        raise ValueError(
            f"Unknown source type: {source_type}. "
            f"Available types: {list(AGENT_REGISTRY.keys())}"
        )
    
    return AGENT_REGISTRY[source_type]()
