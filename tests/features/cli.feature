Feature: The command ricemath

  Scenario: Convert 30 psi to Pa
    When the command runs "convert 30 psi Pa"
    Then the exit code is 0
    And the output starts with "206842.71879505084 Pa"

  Scenario: A dimension mismatch
    When the command runs "convert 1 m s"
    Then the exit code is 1

  Scenario: An unknown subcommand
    When the command runs "frobnicate"
    Then the exit code is 2

  Scenario: A value out of range
    When the command runs "convert 1e301 m ft"
    Then the exit code is 3

  Scenario: A missing library
    Given the package "pyrmathunitsglue" is not installed
    When the command runs "convert 1 m ft"
    Then the exit code is 4

  Scenario: The json option
    When the command runs "convert 30 psi Pa --json"
    Then the output is one JSON object
