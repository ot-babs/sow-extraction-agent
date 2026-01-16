"""
Specialized SOW Type Agents.

Each agent is optimized for extracting a specific type of source of wealth.
They run in parallel via the orchestrator.

Now uses knowledge_base/sow_requirements.json for accurate field requirements!
"""

from langchain_core.prompts import ChatPromptTemplate

from agents.base_agent import BaseSOWAgent, get_cot_template
from config.prompts import get_field_requirements_text
from models.sow_types import get_required_fields


class EmploymentIncomeAgent(BaseSOWAgent):
    """Agent specialized in extracting employment income sources."""
    
    def get_source_type(self) -> str:
        return "employment_income"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        # Get the actual required fields from the knowledge base
        fields_text = get_field_requirements_text("employment_income")
        field_names = get_required_fields("employment_income")
        
        template = get_cot_template("Employment Income", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR EMPLOYMENT INCOME
- Look for: job titles, company names, salary figures, employment dates
- Trace: How did they get this job? Prior career progression?
- Verify: Is the income level consistent with the role/industry?
- Note multiple employment periods separately if mentioned
"""
        return ChatPromptTemplate.from_template(template)


class BusinessIncomeAgent(BaseSOWAgent):
    """Agent specialized in extracting business income sources."""
    
    def get_source_type(self) -> str:
        return "business_income"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("business_income")
        field_names = get_required_fields("business_income")
        
        template = get_cot_template("Business Income", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR BUSINESS INCOME
- Look for: business name, industry, ownership percentage, revenue/profit figures
- Trace: How was the business started or acquired? Initial funding source?
- Verify: Is the income level consistent with the business type/size?
- Distinguish from business dividends (different fields required)
"""
        return ChatPromptTemplate.from_template(template)


class BusinessDividendsAgent(BaseSOWAgent):
    """Agent specialized in extracting business dividends sources."""
    
    def get_source_type(self) -> str:
        return "business_dividends"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("business_dividends")
        field_names = get_required_fields("business_dividends")
        
        template = get_cot_template("Business Dividends", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR BUSINESS DIVIDENDS
- Look for: company name, dividend amounts, share ownership percentage
- Trace: How did they acquire shares? Were shares inherited, purchased, or granted?
- Verify: Is dividend amount consistent with ownership and company performance?
- Note the period over which dividends were received
"""
        return ChatPromptTemplate.from_template(template)


class SaleOfBusinessAgent(BaseSOWAgent):
    """Agent specialized in extracting sale of business sources."""
    
    def get_source_type(self) -> str:
        return "sale_of_business"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("sale_of_business")
        field_names = get_required_fields("sale_of_business")
        
        template = get_cot_template("Sale of Business", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR SALE OF BUSINESS
- Look for: business sold, sale price, sale date, buyer identity
- Trace (CRITICAL): How was the business ORIGINALLY acquired?
  - If inherited, trace the inheritance chain
  - If founded, trace the initial funding
- Verify: Is sale price reasonable for the business type/size?
"""
        return ChatPromptTemplate.from_template(template)


class SaleOfAssetAgent(BaseSOWAgent):
    """Agent specialized in extracting sale of asset sources."""
    
    def get_source_type(self) -> str:
        return "sale_of_asset"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("sale_of_asset")
        field_names = get_required_fields("sale_of_asset")
        
        template = get_cot_template("Sale of Asset", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR SALE OF ASSET
- Look for: asset description, sale price, sale date
- Trace: How was the asset originally acquired? Purchase, inheritance, gift?
- Verify: Is sale price reasonable for the asset type?
- Note: This is for non-property assets (stocks, art, vehicles, etc.)
"""
        return ChatPromptTemplate.from_template(template)


class SaleOfPropertyAgent(BaseSOWAgent):
    """Agent specialized in extracting sale of property sources."""
    
    def get_source_type(self) -> str:
        return "sale_of_property"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("sale_of_property")
        field_names = get_required_fields("sale_of_property")
        
        template = get_cot_template("Sale of Property", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR SALE OF PROPERTY
- Look for: property address, property type, sale price, sale date
- Trace: How was the property originally acquired?
  - If purchased, when and for how much?
  - If inherited, trace the inheritance chain
- Verify: Is sale price reasonable for the property location/type?
"""
        return ChatPromptTemplate.from_template(template)


class InheritanceAgent(BaseSOWAgent):
    """Agent specialized in extracting inheritance sources."""
    
    def get_source_type(self) -> str:
        return "inheritance"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("inheritance")
        field_names = get_required_fields("inheritance")
        
        template = get_cot_template("Inheritance", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR INHERITANCE (CRITICAL - REQUIRES DEEP TRACING)
- Look for: deceased's name, relationship, inheritance amount, date of death
- TRACE (CRITICAL): The field 'original_source_of_deceased_wealth' is REQUIRED!
  - What was the ORIGINAL source of the deceased's wealth?
  - Did they earn it through employment? Own a business?
  - Did they themselves inherit it? (trace further!)
- Verify: Is the relationship clear? Is the timeline consistent?
- This is a compliance-critical field - do not skip the origin tracing!
"""
        return ChatPromptTemplate.from_template(template)


class GiftAgent(BaseSOWAgent):
    """Agent specialized in extracting gift sources."""
    
    def get_source_type(self) -> str:
        return "gift"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("gift")
        field_names = get_required_fields("gift")
        
        template = get_cot_template("Gift", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR GIFT (CRITICAL - REQUIRES DONOR TRACING)
- Look for: donor name, relationship, gift value, date
- TRACE (CRITICAL): The field 'donor_source_of_wealth' is REQUIRED!
  - How did the donor accumulate their wealth?
  - Employment? Business? Inheritance? (trace further if so!)
- Verify: Is gift amount consistent with donor's known wealth?
- This is a compliance-critical field - do not skip the donor's source!
"""
        return ChatPromptTemplate.from_template(template)


class DivorceSettlementAgent(BaseSOWAgent):
    """Agent specialized in extracting divorce settlement sources."""
    
    def get_source_type(self) -> str:
        return "divorce_settlement"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("divorce_settlement")
        field_names = get_required_fields("divorce_settlement")
        
        template = get_cot_template("Divorce Settlement", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR DIVORCE SETTLEMENT
- Look for: settlement amount, date, former spouse, court jurisdiction
- Trace: What was the original source of marital assets?
  - Joint earnings? One spouse's business? Inherited property?
- Verify: Is settlement amount consistent with disclosed assets?
- Note the duration of marriage if mentioned
"""
        return ChatPromptTemplate.from_template(template)


class LotteryWinningsAgent(BaseSOWAgent):
    """Agent specialized in extracting lottery winnings sources."""
    
    def get_source_type(self) -> str:
        return "lottery_winnings"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("lottery_winnings")
        field_names = get_required_fields("lottery_winnings")
        
        template = get_cot_template("Lottery Winnings", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR LOTTERY WINNINGS
- Look for: lottery name/type, winning amount, date of win, country
- Trace: This is typically a "terminal" source (no further tracing needed)
- Verify: Is there official documentation mentioned?
- Note: Record gross amount won (before any taxes)
"""
        return ChatPromptTemplate.from_template(template)


class InsurancePayoutAgent(BaseSOWAgent):
    """Agent specialized in extracting insurance payout sources."""
    
    def get_source_type(self) -> str:
        return "insurance_payout"
    
    def get_extraction_prompt(self) -> ChatPromptTemplate:
        fields_text = get_field_requirements_text("insurance_payout")
        field_names = get_required_fields("insurance_payout")
        
        template = get_cot_template("Insurance Payout", fields_text, field_names)
        template += """

## SPECIAL INSTRUCTIONS FOR INSURANCE PAYOUT
- Look for: insurance provider, policy type, payout amount, date
- Trace: What event triggered the payout? (death, accident, property damage)
- Verify: Is payout amount consistent with policy type?
- Note: Distinguish from inheritance if triggered by a death
"""
        return ChatPromptTemplate.from_template(template)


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
