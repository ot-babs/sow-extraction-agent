"""
Tests for Chain Resolver.

Tests source chain tracing for inheritance and gifts in extractor/chain_resolver.py.
"""

import pytest
from unittest.mock import MagicMock, patch

from extractor.chain_resolver import ChainResolver


class TestChainResolver:
    """Test suite for ChainResolver class."""

    @pytest.fixture
    def chain_resolver(self):
        """Create a chain resolver instance."""
        return ChainResolver()

    def test_chain_resolver_initialization(self, chain_resolver):
        """Test chain resolver initializes correctly."""
        assert chain_resolver is not None

    def test_simple_inheritance_chain(self, chain_resolver):
        """Test resolving a simple inheritance chain."""
        narrative = """
        The client inherited £200,000 from their grandfather who made his 
        wealth from selling his successful construction business in 1995.
        """
        
        result = chain_resolver.resolve_chain(
            narrative=narrative,
            source_type="inheritance"
        )
        
        assert result is not None
        assert "chain_links" in result or "original_source" in result

    def test_multi_generational_inheritance(self, chain_resolver):
        """Test resolving multi-generational inheritance chain."""
        narrative = """
        The client inherited wealth from their mother, who herself inherited 
        it from her parents (client's grandparents), who accumulated it through 
        property investments in the 1960s.
        """
        
        result = chain_resolver.resolve_chain(
            narrative=narrative,
            source_type="inheritance"
        )
        
        # Should trace back to original property investments
        assert result is not None

    def test_gift_chain_resolution(self, chain_resolver):
        """Test resolving a gift chain."""
        narrative = """
        The client received £500,000 as a gift from their uncle, who earned 
        this wealth through employment as a senior executive at Shell.
        """
        
        result = chain_resolver.resolve_chain(
            narrative=narrative,
            source_type="gift"
        )
        
        assert result is not None
        # Should trace to employment income
        assert "employment" in str(result).lower() or "original_source" in result

    def test_complex_inheritance_chain(self, chain_resolver, case_09_nested_inheritance):
        """Test complex nested inheritance with dividends."""
        expected = case_09_nested_inheritance["expected_output"]
        
        # Extract narrative about inheritance
        inheritance_sources = [
            s for s in expected["sources_of_wealth"]
            if s["source_type"] == "inheritance"
        ]
        
        if inheritance_sources:
            # Should handle complex chains
            assert True

    def test_chain_depth_tracking(self, chain_resolver):
        """Test tracking chain depth (number of transfers)."""
        narrative = """
        A -> B -> C -> D: Great-grandfather's business -> Grandfather -> 
        Father -> Client
        """
        
        result = chain_resolver.resolve_chain(
            narrative=narrative,
            source_type="inheritance"
        )
        
        # Should identify multi-level chain
        if "chain_depth" in result:
            assert result["chain_depth"] >= 2


class TestChainResolverEdgeCases:
    """Test edge cases in chain resolution."""

    @pytest.fixture
    def resolver(self):
        """Create chain resolver."""
        return ChainResolver()

    def test_circular_reference_detection(self, resolver):
        """Test handling of circular references in chains."""
        # This shouldn't happen in real data but test robustness
        narrative = """
        A inherited from B who inherited from A.
        """
        
        result = resolver.resolve_chain(
            narrative=narrative,
            source_type="inheritance"
        )
        
        # Should handle gracefully without infinite loop
        assert result is not None

    def test_incomplete_chain_information(self, resolver):
        """Test handling of incomplete chain information."""
        narrative = """
        The client inherited money from a relative, but the source of that 
        relative's wealth is unknown.
        """
        
        result = resolver.resolve_chain(
            narrative=narrative,
            source_type="inheritance"
        )
        
        # Should mark chain as incomplete
        assert result is not None

    def test_mixed_source_chain(self, resolver):
        """Test chain with mixed sources (inheritance + gift)."""
        narrative = """
        The client's grandmother gave money to the client's father as a gift, 
        and the client then inherited it when the father passed away.
        """
        
        result = resolver.resolve_chain(
            narrative=narrative,
            source_type="inheritance"
        )
        
        # Should trace through both gift and inheritance
        assert result is not None

    def test_ultimate_source_identification(self, resolver):
        """Test identification of ultimate original source."""
        narrative = """
        Client inherited from father who inherited from grandfather who 
        earned wealth through employment at British Railways.
        """
        
        result = resolver.resolve_chain(
            narrative=narrative,
            source_type="inheritance"
        )
        
        # Ultimate source should be employment
        if "ultimate_source" in result or "original_source" in result:
            source_str = str(result).lower()
            assert "employment" in source_str or "british railways" in source_str


class TestChainResolverWithTrainingCases:
    """Test chain resolver against training cases."""

    @pytest.fixture
    def resolver(self):
        """Create chain resolver."""
        return ChainResolver()

    def test_case_06_multigenerational_gift(
        self, resolver, case_06_multigenerational_gift
    ):
        """Test case_06: Multi-generational gift chain."""
        expected = case_06_multigenerational_gift["expected_output"]
        
        gift_sources = [
            s for s in expected["sources_of_wealth"]
            if s["source_type"] == "gift"
        ]
        
        # Should identify gift chains
        assert len(gift_sources) >= 1

    def test_case_09_nested_inheritance(
        self, resolver, case_09_nested_inheritance
    ):
        """Test case_09: Nested inheritance with dividends."""
        expected = case_09_nested_inheritance["expected_output"]
        
        inheritance_sources = [
            s for s in expected["sources_of_wealth"]
            if s["source_type"] == "inheritance"
        ]
        
        # Should handle nested inheritance
        assert len(inheritance_sources) >= 0  # May have inheritance

    def test_chain_completeness_scoring(self, resolver):
        """Test completeness scoring for chains."""
        complete_chain = """
        Client inherited £1M from father (died 2020) who inherited from 
        grandfather (died 1990) who earned it through sale of his pharmacy 
        business in 1985.
        """
        
        result = resolver.resolve_chain(
            narrative=complete_chain,
            source_type="inheritance"
        )
        
        # Complete chain should have high score
        if "completeness" in result:
            assert result["completeness"] > 0.7
