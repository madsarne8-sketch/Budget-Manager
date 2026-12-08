# AI Disclosure – Practice 2

## AI tool used

ChatGPT by OpenAI was used extensively to develop this project. The Practice 2 PDF permits generative AI, and the work described below is AI-assisted.

## Scope of assistance

ChatGPT reviewed the available Practice 1 ZIP and the Practice 2 instructions and extended the previous application. In this development session, ChatGPT wrote the new `src/budget_manager/analysis.py`, modified `src/budget_manager/cli.py` and `validation.py`, expanded the sample CSV files, added `tests/test_analysis.py`, prepared `requirements.txt` and `.gitignore`, generated the example exports, and rewrote `README.md`, `DESIGN.md` and this disclosure. The existing Practice 1 modules and six tests were retained. ChatGPT also executed the automated tests, investigated a failed test expectation and corrected that test, then reran the suite.

## Purpose

AI was used to help implement pandas operations, improve validation and error messages, organise the extension, develop automated test coverage, debug failures and check the written requirements against the code.

## Existing project and personal contribution

Practice 2 builds on the previously submitted Practice 1 project, which already included command-line transaction entry, CSV storage, calculations, validation and tests. The new Practice 2 implementation was substantially AI-generated. In addition to the automated tests run by ChatGPT, I personally checked the two verification examples documented below and confirmed that they worked as intended. This personal check is separate from the 34-test automated suite executed by ChatGPT. Other personal review, code changes or explanations are not claimed unless I complete them.

## Verification example 1 – monthly summary

Input in the new automated test: EUR salary income 1,000, EUR food expense 100 and EUR transport expense 50, all in January 2026. Independently expected income = 1,000, expenses = 150 and balance = 850 EUR. Actual test result from execution here: 1,000 income, 150 expenses and 850 balance (passed). No program correction was required for this calculation.

## Verification example 2 – duplicate IDs

Input: two different EUR income records with ID `T001` (100 and 999) and a EUR food expense with ID `T002` (10). Expected: both duplicated `T001` entries are invalid and excluded; one valid transaction remains, with expenses of 10 EUR. Actual result observed in the automated test: 2 invalid, 1 valid, 10 EUR expenses (passed). No program correction was required for duplicate handling.

During test development, one **test case** incorrectly expected an overwrite error when the export target filenames did not equal the original input filename. The test was corrected to use an input actually named `monthly_summary.csv`, and the rerun passed. This was a test expectation correction, not a discovered error in the production export function.

## How the main pandas operations work

- **Monthly grouping:** pandas converts transaction dates to year-month values, groups valid records by year-month and currency, then sums income and expenses separately. Balance equals income minus expenses.
- **Category percentage:** the program groups expense records by category and currency, then divides the category expense by the total expenses for that same currency in the filtered data. The percentage is not calculated when expenses are zero.
- **Invalid-row handling:** the program loads the CSV as text, checks each record, records errors with source row numbers and excludes invalid or duplicated entries only from the in-memory analysis. The original CSV is not changed.

## Student review record

The two examples above were first executed by ChatGPT in the development environment. I have since personally checked both examples and confirmed that the observed results matched the expected results. ChatGPT separately ran the full automated test suite. I have not claimed additional personal code edits, an independent run of all 34 automated tests, or other reviews that I have not specifically confirmed.
