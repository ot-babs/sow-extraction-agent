"""
Chain Resolver.

This module handles source chain resolution for inheritance and gift
sources of wealth, tracing the original source of the donor's or
deceased's wealth.

Features:
- Multi-level chain tracing
- Compliance flag detection
- Gap identification in chains
- Support for nested sources
"""

import json
import logging
from typing import Any, Optional

from models import SourceOfWealth
from services import get_llm_client
from config import get_chain_prompt, SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class ChainResolver:
    """
    Resolver for source chains in inheritance and gift scenarios.
    
    Traces the chain of wealth to understand how the donor (gift)
    or deceased (inheritance) originally accumulated their wealth.
    
    This is critical for compliance as regulators require understanding
    the ultimate source of funds, not just the immediate source.
    
    Example:
        ```python
        resolver = ChainResolver()
        chain = resolver.resolve(
            source=gift_source,
            narrative="John received £1M from his father..."
        )
        ```
    """
    
    def __init__(self, use_cache: bool = True, max_depth: int = 3):
        """
        Initialize the chain resolver.
        
        Args:
            use_cache: Whether to use LLM response caching
            max_depth: Maximum depth for chain resolution
        """
        self.use_cache = use_cache
        self.max_depth = max_depth
        self.llm_client = get_llm_client(use_cache=use_cache)
        
        logger.info(f"ChainResolver initialized: cache={use_cache}, max_depth={max_depth}")
    
    def resolve(
        self,
        source: SourceOfWealth,
        narrative: str,
    ) -> Optional[dict[str, Any]]:
        """
        Resolve the source chain for a gift or inheritance.
        
        Args:
            source: The SourceOfWealth to resolve
            narrative: Original narrative text
            
        Returns:
            Dictionary with chain analysis, or None if not applicable
        """
        if source.source_type not in ("inheritance", "gift"):
            logger.debug(f"Chain resolution not applicable for {source.source_type}")
            return None
        
        logger.info(f"Resolving chain for {source.source_id} ({source.source_type})")
        
        # Build the prompt
        source_json = json.dumps({
            "source_type": source.source_type,
            "source_id": source.source_id,
            "extracted_fields": source.extracted_fields,
        }, indent=2)
        
        prompt = get_chain_prompt(
            source_type=source.source_type,
            narrative=narrative,
            source_json=source_json,
            source_id=source.source_id,
        )
        
        try:
            response = self.llm_client.chat_json(prompt)
            
            # Process the chain analysis
            chain_analysis = self._process_chain_response(response, source)
            
            logger.info(
                f"Chain resolved for {source.source_id}: "
                f"depth={chain_analysis.get('chain_depth', 0)}, "
                f"complete={chain_analysis.get('chain_complete', False)}"
            )
            
            return chain_analysis
            
        except Exception as e:
            logger.error(f"Failed to resolve chain for {source.source_id}: {e}")
            return {
                "source_id": source.source_id,
                "chain_depth": 0,
                "chain": [],
                "chain_analysis": None,
                "chain_complete": False,
                "gaps_in_chain": [f"Chain resolution failed: {e}"],
                "compliance_flags": ["Unable to verify source chain"],
            }
    
    def _process_chain_response(
        self,
        response: dict[str, Any],
        source: SourceOfWealth,
    ) -> dict[str, Any]:
        """
        Process the LLM response for chain resolution.
        
        Args:
            response: LLM response dictionary
            source: Original source
            
        Returns:
            Processed chain analysis
        """
        chain_depth = response.get("chain_depth", 0)
        chain_analysis = response.get("chain_analysis", [])
        chain_complete = response.get("chain_complete", False)
        gaps = response.get("gaps_in_chain", [])
        compliance_flags = response.get("compliance_flags", [])
        
        # Build the chain
        chain = []
        for level_data in chain_analysis:
            chain.append({
                "level": level_data.get("level", 0),
                "person": level_data.get("person", "Unknown"),
                "relationship": level_data.get("relationship", "Unknown"),
                "source_of_their_wealth": level_data.get("source_of_their_wealth"),
                "confidence": level_data.get("confidence", 0.0),
            })
        
        # Add compliance flags for incomplete chains
        if not chain_complete:
            if "Incomplete source chain - further verification required" not in compliance_flags:
                compliance_flags.append("Incomplete source chain - further verification required")
        
        # Flag deep chains that need more scrutiny
        if chain_depth >= self.max_depth:
            compliance_flags.append(f"Deep source chain ({chain_depth} levels) - enhanced due diligence recommended")
        
        return {
            "source_id": source.source_id,
            "chain_depth": chain_depth,
            "chain": chain,
            "chain_analysis": {
                "complete": chain_complete,
                "gaps": gaps,
            },
            "chain_complete": chain_complete,
            "gaps_in_chain": gaps,
            "compliance_flags": compliance_flags,
        }
    
    def resolve_batch(
        self,
        sources: list[SourceOfWealth],
        narrative: str,
    ) -> dict[str, dict[str, Any]]:
        """
        Resolve chains for multiple sources.
        
        Args:
            sources: List of sources to resolve
            narrative: Original narrative text
            
        Returns:
            Dictionary mapping source_id to chain analysis
        """
        results = {}
        
        for source in sources:
            if source.source_type in ("inheritance", "gift"):
                result = self.resolve(source, narrative)
                if result:
                    results[source.source_id] = result
        
        return results
    
    def get_compliance_summary(
        self,
        chain_results: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Generate a compliance summary from chain resolutions.
        
        Args:
            chain_results: Dictionary of chain analysis results
            
        Returns:
            Summary of compliance flags and gaps
        """
        all_flags = []
        all_gaps = []
        incomplete_chains = []
        
        for source_id, chain_data in chain_results.items():
            all_flags.extend(chain_data.get("compliance_flags", []))
            all_gaps.extend(chain_data.get("gaps_in_chain", []))
            
            if not chain_data.get("chain_complete", False):
                incomplete_chains.append(source_id)
        
        # Deduplicate flags
        unique_flags = list(set(all_flags))
        unique_gaps = list(set(all_gaps))
        
        return {
            "total_chains_analyzed": len(chain_results),
            "complete_chains": len(chain_results) - len(incomplete_chains),
            "incomplete_chains": len(incomplete_chains),
            "incomplete_chain_ids": incomplete_chains,
            "compliance_flags": unique_flags,
            "information_gaps": unique_gaps,
            "requires_enhanced_due_diligence": len(unique_flags) > 0,
        }
