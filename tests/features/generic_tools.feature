Feature: Generic tools over the catalog

  Scenario: Search returns at most the limit
    Given the catalog of the pilot libraries
    When search_functions runs with query "uncertainty" and limit 3
    Then it returns at most 3 rows

  Scenario: Describe an unknown function
    Given the catalog of the pilot libraries
    When describe_function runs for the unknown function "nope" in "gum"
    Then the error names the field "function"

  Scenario: A number out of range
    Given the catalog of the pilot libraries
    When call_function runs with the value 1e301
    Then the error is LimitError with limit set

  Scenario: A library that is not installed
    Given the package of the library "gum" cannot be imported
    When call_function runs for "gum"
    Then NotInstalledError names the package and the install line
