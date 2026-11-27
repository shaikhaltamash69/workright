# MOHRE Contract Templates

This folder contains official MOHRE employment contract templates for testing.

## Files

### Full-time Job Offer
- **File**: `full_time_job_offer.pdf`
- **Source**: MOHRE official specimen
- **Purpose**: Test offer-to-contract consistency checks
- **Contains**: Job Offer Number (B0000000AE), placeholder dates (00/00/0000)

### Part-time Contract
- **File**: `part_time_contract.pdf`
- **Source**: MOHRE official specimen
- **Purpose**: MVP test case for contract analysis
- **Note**: Contains salary mismatch (3,500 stated, 2,475 in components) - good test case

## Usage

These are **specimen forms** from MOHRE with placeholder data:
- Job Offer No: B0000000AE
- Dates: 00/00/0000
- Fields: xxxx placeholders

They are safe to commit as they contain no real personal data.

## Contract Structure

Both forms use the same 5-article layout:
1. Job details and term
2. Salary and allowances
3. Working hours and overtime
4. Leave entitlements
5. Termination and notice

## Consistency Check

The contract form references "Job Offer No." which links to the offer.
Check that:
- Offer number matches
- Dates are consistent
- Salary matches (components sum to total)
- Term matches (limited/unlimited)

## For MVP

Use the part-time contract as a stand-in for full-time contracts.
Both follow Federal Decree-Law No. 33 of 2021.
