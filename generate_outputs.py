#!/usr/bin/env python3
"""
Generate extraction outputs for all 15 training and holdout cases.

This script runs the SOWReasoningAgent on all cases and saves the
generated outputs to the generated_outputs/ folder.

Usage:
    python generate_outputs.py
    python generate_outputs.py --case 01  # Single case
    python generate_outputs.py --training  # Training cases only
    python generate_outputs.py --holdout   # Holdout cases only
"""

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from agents import get_reasoning_agent
from extractor.document_parser import DocumentParser
from models.kb_models import KnowledgeBase

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Case definitions
TRAINING_CASES = [
    "case_01_employment_simple",
    "case_02_property_sale",
    "case_03_employment_property",
    "case_04_inheritance_partial",
    "case_05_business_income_dividends",
    "case_06_multigenerational_gift",
    "case_07_multiple_sources_hnw",
    "case_08_joint_account",
    "case_09_nested_inheritance_dividends",
    "case_10_international_complexity",
]

HOLDOUT_CASES = [
    "case_11_vague_narrative",
    "case_12_divorce_chain",
    "case_13_lottery_gift",
    "case_14_insurance_inheritance",
    "case_15_business_earnout",
]


def get_case_path(case_name: str) -> Path:
    """Get the path to a case folder."""
    project_root = Path(__file__).parent
    
    # Check training data
    training_path = project_root / "training_data" / case_name
    if training_path.exists():
        return training_path
    
    # Check holdout data
    holdout_path = project_root / "holdout_data" / case_name
    if holdout_path.exists():
        return holdout_path
    
    raise FileNotFoundError(f"Case not found: {case_name}")


def extract_case_id(case_name: str) -> str:
    """Extract case ID from case name (e.g., 'case_01_employment_simple' -> '01')."""
    parts = case_name.split("_")
    if len(parts) >= 2 and parts[1].isdigit():
        return parts[1]
    return case_name


def process_case(
    case_name: str,
    agent,
    parser: DocumentParser,
    output_dir: Path,
    verbose: bool = True,
) -> dict:
    """Process a single case and save the output."""
    case_id = extract_case_id(case_name)
    logger.info(f"Processing {case_name}...")
    
    try:
        # Get case path and input file
        case_path = get_case_path(case_name)
        input_file = case_path / "input_narrative.docx"
        
        if not input_file.exists():
            logger.error(f"Input file not found: {input_file}")
            return {"error": f"Input file not found: {input_file}"}
        
        # Parse document
        narrative = parser.parse(str(input_file))
        if not narrative:
            logger.error(f"Failed to parse document: {input_file}")
            return {"error": f"Failed to parse document"}
        
        # Progress callback for verbose mode
        def on_step(step: str):
            if verbose:
                print(f"  → {step}")
        
        # Extract using agent
        state = agent.extract(
            narrative=narrative,
            case_id=case_id,
            on_step=on_step if verbose else None,
        )
        
        # Convert to output format
        output = state.to_output_json()
        
        # Save output
        output_file = output_dir / f"{case_name}_output.json"
        with open(output_file, "w") as f:
            json.dump(output, f, indent=2)
        
        logger.info(f"✅ Saved: {output_file}")
        
        # Return summary
        return {
            "case_id": case_id,
            "case_name": case_name,
            "sources_found": output.get("summary", {}).get("total_sources_identified", 0),
            "completeness": output.get("summary", {}).get("overall_completeness_score", 0),
            "output_file": str(output_file),
        }
        
    except Exception as e:
        logger.error(f"❌ Failed to process {case_name}: {e}")
        return {"error": str(e), "case_name": case_name}


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Generate SOW extraction outputs")
    parser.add_argument("--case", type=str, help="Process a single case (e.g., '01' or 'case_01_employment_simple')")
    parser.add_argument("--training", action="store_true", help="Process only training cases")
    parser.add_argument("--holdout", action="store_true", help="Process only holdout cases")
    parser.add_argument("--quiet", action="store_true", help="Suppress step-by-step output")
    args = parser.parse_args()
    
    # Create output directory
    project_root = Path(__file__).parent
    output_dir = project_root / "generated_outputs"
    output_dir.mkdir(exist_ok=True)
    
    # Determine which cases to process
    cases_to_process = []
    
    if args.case:
        # Single case
        case_input = args.case
        # Find matching case
        all_cases = TRAINING_CASES + HOLDOUT_CASES
        matching = [c for c in all_cases if case_input in c]
        if matching:
            cases_to_process = matching
        else:
            logger.error(f"Case not found: {case_input}")
            sys.exit(1)
    elif args.training:
        cases_to_process = TRAINING_CASES
    elif args.holdout:
        cases_to_process = HOLDOUT_CASES
    else:
        # All cases
        cases_to_process = TRAINING_CASES + HOLDOUT_CASES
    
    logger.info(f"Processing {len(cases_to_process)} cases...")
    logger.info(f"Output directory: {output_dir}")
    
    # Initialize components
    agent = get_reasoning_agent()
    doc_parser = DocumentParser()
    
    # Process each case
    results = []
    for case_name in cases_to_process:
        result = process_case(
            case_name=case_name,
            agent=agent,
            parser=doc_parser,
            output_dir=output_dir,
            verbose=not args.quiet,
        )
        results.append(result)
        print()  # Blank line between cases
    
    # Print summary
    print("\n" + "=" * 60)
    print("GENERATION SUMMARY")
    print("=" * 60)
    
    successful = [r for r in results if "error" not in r]
    failed = [r for r in results if "error" in r]
    
    print(f"\n✅ Successful: {len(successful)}/{len(results)}")
    for r in successful:
        print(f"   - {r['case_name']}: {r['sources_found']} sources, {r['completeness']:.0%} complete")
    
    if failed:
        print(f"\n❌ Failed: {len(failed)}")
        for r in failed:
            print(f"   - {r.get('case_name', 'unknown')}: {r['error']}")
    
    # Save summary
    summary_file = output_dir / "generation_summary.json"
    summary = {
        "generated_at": datetime.now().isoformat(),
        "total_cases": len(results),
        "successful": len(successful),
        "failed": len(failed),
        "results": results,
    }
    with open(summary_file, "w") as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n📄 Summary saved: {summary_file}")
    
    # Exit with error if any failed
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
