Feature: The server has the published ricemath libraries

  Scenario: The catalog has all 85 libraries with helmholtz and nufft
    Given the catalog
    Then it has 85 libraries
    And helmholtz and nufft are found by search_functions with at least one callable function each

  Scenario: README pages, actor.json and tests have the catalog numbers
    Given the README pages, actor.json, the tests and the catalog
    When their library and function numbers are compared
    Then each one has the same numbers as the catalog

  Scenario: Generated catalog stubs are outside lint and the code folders stay in lint
    Given the root pyproject.toml
    When its lint settings are read
    Then [tool.ruff] has extend-exclude = ["tests/fixtures", "catalog/sources"] and force-exclude = true
    And [tool.pyright] has ignore = ["catalog/sources"]
