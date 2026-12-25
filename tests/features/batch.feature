Feature: Call one function for many rows

  Scenario: 1001 rows are refused
    Given 1001 rows of coverage_factor
    When batch_call runs
    Then the answer is a LimitError with got 1001

  Scenario: One bad row does not stop the others
    Given one bad row among good rows
    When batch_call runs
    Then only the bad row has an error

  Scenario: Batch results equal call_function results
    Given the fixture rows of convert_text
    When batch_call runs
    Then each result equals the result of call_function

  Scenario: A CSV file with one bad row
    Given a CSV file with one bad row
    When ricemath batch runs
    Then all rows are written and the exit code is 1
