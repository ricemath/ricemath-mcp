Feature: Named measurement tools

  Scenario: Convert 30 psi to Pa
    Given the pilot libraries are installed
    When convert_units runs with 30 from "psi" to "Pa"
    Then the value is 206842.71879505084 and the unit is "Pa"

  Scenario: Metres and seconds do not convert
    Given the pilot libraries are installed
    When convert_units runs with 1 from "m" to "s"
    Then the tool error is "DimensionMismatchError" with the field "to_unit"

  Scenario: Metres and seconds have different dimensions
    Given the pilot libraries are installed
    When check_dimensions runs for "m" and "s"
    Then the dimensions are not the same

  Scenario: A standard deviation that is not negative
    Given the pilot libraries are installed
    When propagate_uncertainty runs with nominal 2.5 and std_dev 0.05 for "x_times_x"
    Then the nominal is 6.25 and the std_dev is 0.25
