Feature: Privacy check allows only the null device and the random device

  Scenario: Only the null device and the random device /dev/urandom are allowed
    Given the path "/dev/null"
    When allowed_file checks the path
    Then the check answers allowed
    Given the path "/dev/urandom"
    When allowed_file checks the path
    Then the check answers allowed
    Given the path "/dev/random"
    When allowed_file checks the path
    Then the check answers refused
    Given the path "/dev/urandom.txt"
    When allowed_file checks the path
    Then the check answers refused
    Given the path "/dev"
    When allowed_file checks the path
    Then the check answers refused
