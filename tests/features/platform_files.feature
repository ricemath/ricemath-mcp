Feature: Platform files
  Scenario: Shared platform workflows do not apply and no retired macOS runner is named
    Given the workflow files of this pure Python repository
    When the files are listed and read
    Then release-ci.yml and wheels.yml are absent
    And no workflow calls platform-tests.yml or platform-wheels.yml
    And no workflow names the runner macos-13 or macos-14

  Scenario: Text files have LF line ends on every system
    Given the file .gitattributes
    When its rules are read
    Then all files use text=auto with eol=lf
