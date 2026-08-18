#!/usr/bin/env python3
"""
Distill reference templates from Markdown source to YAML format.

This script parses CEA template summary markdown files and extracts risk signals
(items with ⚠️ Rationale: blocks) into a compact YAML format suitable for LLM
inference with caching efficiency.

Usage:
    python scripts/distill.py
    make distill
"""

import re
import sys
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# The summary lines below use emoji, which a default Windows console (cp949) cannot
# encode — the script would traceback after having already written the YAML, which
# reads as a failed run. Force UTF-8 rather than strip the characters.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Reporting categories (report: true only for these)
REPORT_TRUE_CATEGORIES = {
    "agent_spoofing": True,
    "payment_recipient": True,
    "inventory_missing": True,
}


def count_tokens_approx(text: str) -> int:
    """Rough token count: ~4 chars per token."""
    return len(text) // 4


def extract_clause(text: str) -> Optional[str]:
    """Extract clause number from text like 'HDB §8.2(a)–(b)', 'Private §7.2', or '§14-15'."""
    # Match patterns like "§X.X(Y)–(Z)" or "§X.X" or "§X-Y" or "§X.X-Y"
    match = re.search(r'§[0-9\.]+(?:\([a-z\)\-–]+\))?(?:-[0-9]+)?', text)
    if match:
        return match.group(0)
    return None


def extract_rationale_block(text: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Extract ⚠️ Rationale: block and [Source: ...] block from markdown text.
    Returns (rationale, source).
    """
    rationale = None
    source = None

    # Find ⚠️ Rationale: block
    rationale_match = re.search(
        r'⚠️ Rationale:(.+?)(?=\n\n|\Z)', text, re.DOTALL
    )
    if rationale_match:
        rationale_text = rationale_match.group(1).strip()
        # Remove markdown links and clean up
        rationale_text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', rationale_text)
        # Compress to 1-2 sentences
        rationale = ' '.join(rationale_text.split())

    # Find [Source: ...] block
    source_match = re.search(r'\[Source: ([^\]]+)\]', text)
    if source_match:
        source_text = source_match.group(1)
        # Extract institution names only, remove URLs
        sources = []
        for part in source_text.split('|'):
            part = part.strip()
            # Remove URLs
            part = re.sub(r'https?://[^\s]+', '', part)
            part = part.strip()
            if part:
                sources.append(part)
        source = ', '.join(sources) if sources else None

    return rationale, source


def determine_severity(text: str, is_high_risk_section: bool) -> str:
    """Determine severity from explicit markers or context."""
    # Check for explicit severity marking
    if 'Medium-Risk, not High-Risk' in text or '[Medium-Risk' in text:
        return 'medium'
    if 'Classify as High-Risk' in text or 'High-Risk if' in text:
        return 'high'
    if 'this is a Medium-Risk signal' in text:
        return 'medium'

    # Default to section context
    return 'high' if is_high_risk_section else 'medium'


def determine_report(signal_id: str) -> bool:
    """Determine if signal should be reported to user."""
    # Extract category from ID (e.g., "hdb_payment_recipient" -> "payment_recipient")
    for category, should_report in REPORT_TRUE_CATEGORIES.items():
        if category in signal_id:
            return should_report
    return False


def parse_markdown(file_path: Path) -> Tuple[str, List[Dict]]:
    """Parse a reference markdown file and extract risk signals with rationales."""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    template_type = 'hdb' if 'HDB' in content else 'private'
    signals = []

    # Split content into sections
    is_high_risk = 'High-Risk' in content

    # Find all bullet items that contain ⚠️ Rationale:
    # Pattern: "- trigger text" followed by whitespace line and rationale block
    pattern = r'- (.+?)\n[ ]*\n  ⚠️ Rationale:'
    matches = re.finditer(pattern, content)

    for match in matches:
        trigger = match.group(1).strip()

        # Extract rationale block from content after the match
        # Find the start of the rationale content
        rationale_start = match.end()
        # Find the next bullet point or section header
        next_bullet = re.search(r'\n- |  \n## ', content[rationale_start:])
        if next_bullet:
            rationale_end = rationale_start + next_bullet.start()
        else:
            rationale_end = len(content)

        rationale_block = content[rationale_start:rationale_end]

        # Determine if this is from High-Risk or Medium-Risk section
        # by checking position in file
        match_pos = match.start()
        section_before = content[:match_pos]

        is_this_high_risk = section_before.rfind('High-Risk') > section_before.rfind('Medium-Risk')

        # Extract rationale and source from the full block
        full_block = f'⚠️ Rationale:{rationale_block}'
        rationale, source = extract_rationale_block(full_block)

        # If source was not found, try to extract from rationale_block directly
        if not source:
            source_match = re.search(r'\[Source: ([^\]]+)\]', rationale_block)
            if source_match:
                source_text = source_match.group(1)
                # Extract institution names only, remove URLs
                sources = []
                for part in source_text.split('|'):
                    part = part.strip()
                    # Extract domain/name from URL if present
                    url_match = re.search(r'https?://([^/]+)', part)
                    if url_match:
                        domain = url_match.group(1)
                        # Map common domains to institution names
                        if 'cea.gov.sg' in domain:
                            sources.append('CEA')
                        elif 'police.gov.sg' in domain:
                            sources.append('SPF Advisory Feb 2024')
                        elif 'courts.gov.sg' in domain:
                            sources.append('courts.gov.sg')
                        elif 'elitigation.sg' in domain:
                            sources.append('elitigation.sg')
                        else:
                            sources.append(domain)
                    else:
                        # If no URL, use the text as-is
                        if part:
                            sources.append(part)
                source = ', '.join(sources) if sources else None

        if not rationale:
            continue

        # Extract clause if present
        clause = extract_clause(trigger)
        if not clause:
            clause = extract_clause(rationale_block) if rationale_block else None

        # Determine severity
        severity = determine_severity(
            f'{trigger}\n{rationale_block}' if rationale_block else trigger,
            is_this_high_risk
        )

        # Generate ID
        signal_id = None
        if 'payment' in trigger.lower() and 'recipient' in trigger.lower():
            signal_id = f'{template_type}_payment_recipient'
        elif 'agent' in trigger.lower() and 'identity' in trigger.lower():
            signal_id = f'{template_type}_agent_spoofing'
        elif 'inventory' in trigger.lower() or 'property condition' in trigger.lower():
            signal_id = f'{template_type}_inventory_missing'
        elif 'termination' in trigger.lower():
            signal_id = f'{template_type}_termination_procedural'
        elif 'dispute' in trigger.lower() or 'resolution' in trigger.lower():
            signal_id = f'{template_type}_dispute_resolution'
        elif 'mortgagee' in trigger.lower():
            signal_id = f'{template_type}_mortgagee_approval'

        if signal_id:
            report = determine_report(signal_id)

            # Avoid duplicates
            if not any(s['id'] == signal_id for s in signals):
                signals.append({
                    'id': signal_id,
                    'clause': clause,
                    'trigger': trigger,
                    'severity': severity,
                    'rationale': rationale,
                    'source': source,
                    'report': report,
                })

    return template_type, signals


def generate_yaml_output(template_type: str, signals: List[Dict]) -> str:
    """Generate YAML output for the distilled format."""
    lines = []
    lines.append(f'template: {template_type}')
    lines.append('version: "1.4"')
    lines.append('reference_url: "https://www.cea.gov.sg/real-estate-professionals/agreements-and-checklists/"')
    lines.append('')
    lines.append('risk_signals:')

    # Add signals
    for signal in signals:
        lines.append('  - id: ' + signal['id'])
        if signal['clause']:
            lines.append(f'    clause: "{signal["clause"]}"')
        else:
            lines.append('    clause: null')

        # Escape quotes in trigger
        trigger = signal['trigger'].replace('"', '\\"')
        lines.append(f'    trigger: "{trigger}"')
        lines.append(f'    severity: {signal["severity"]}')

        # Escape quotes in rationale
        rationale = signal['rationale'].replace('"', '\\"') if signal['rationale'] else ''
        lines.append(f'    rationale: "{rationale}"')

        if signal['source']:
            source = signal['source'].replace('"', '\\"')
            lines.append(f'    source: "{source}"')
        else:
            lines.append('    source: null')

        lines.append(f'    report: {"true" if signal["report"] else "false"}')

    # Add user_guidance if dispute_resolution signal exists
    for signal in signals:
        if 'dispute_resolution' in signal['id']:
            lines.append('')
            lines.append('user_guidance:')
            lines.append('  - id: sct_non_excludable')
            lines.append('    text: "Singapore\'s Small Claims Tribunal (max SGD 20,000) cannot be excluded by contract — mandatory protection under law."')
            lines.append(f'    scope: [{signal["id"]}]')
            break

    return '\n'.join(lines) + '\n'


def main():
    """Main entry point."""
    project_root = Path(__file__).parent.parent
    reference_dir = project_root / 'docs' / 'reference'
    distilled_dir = project_root / 'docs' / 'distilled'

    distilled_dir.mkdir(parents=True, exist_ok=True)

    # Process both HDB and Private templates
    files_to_process = [
        ('CEA_HDB_TEMPLATE_SUMMARY.md', 'hdb_signals.yaml'),
        ('CEA_PRIVATE_TEMPLATE_SUMMARY.md', 'private_signals.yaml'),
    ]

    total_source_tokens = 0
    total_distilled_tokens = 0

    for source_file, output_file in files_to_process:
        source_path = reference_dir / source_file
        output_path = distilled_dir / output_file

        if not source_path.exists():
            print(f'⚠️  Warning: {source_path} not found, skipping.')
            continue

        # Read source
        with open(source_path, 'r', encoding='utf-8') as f:
            source_content = f.read()

        total_source_tokens += count_tokens_approx(source_content)

        # Parse and distill
        template_type, signals = parse_markdown(source_path)
        yaml_output = generate_yaml_output(template_type, signals)

        total_distilled_tokens += count_tokens_approx(yaml_output)

        # Write output
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(yaml_output)

        print(f'✅ {source_file} → {output_file}')
        print(f'   Extracted {len(signals)} risk signals with rationales')

    # Print summary
    print(f'\n📊 Token count summary:')
    print(f'   Source files: ~{total_source_tokens:,} tokens')
    print(f'   Distilled YAML: ~{total_distilled_tokens:,} tokens')
    compression_ratio = (1 - total_distilled_tokens / total_source_tokens) * 100 if total_source_tokens > 0 else 0
    print(f'   Compression: {compression_ratio:.1f}% reduction')


if __name__ == '__main__':
    main()
