"""
# NamePlateView.py
# View class responsible for formatting and rendering employee pages to the 16x2 LCD display
# Author: Orlando
"""

from Log import *
from Employee import Employee, Faculty, Administrator


class NamePlateView:
    """
    View component that manages LCD text formatting, padding, and multi-page
    cycling for different employee types.

    Parameters:
    ----------
    display : LCDDisplay
        Instance of LCDDisplay from Displays.py

    Examples:
    ---------
    1. view = NamePlateView(lcd)
       view.showEmployee(faculty_emp)
       view.nextPage(faculty_emp)
    """

    def __init__(self, display):
        self._display = display
        self._pageIndex = 0
        Log.i("NamePlateView initialized")

    def _formatLine(self, text):
        """Pad or truncate string to exactly 16 characters to overwrite dirty LCD cells."""
        return f"{str(text):<16}"[:16]

    def _getPagesForEmployee(self, employee):
        """Construct the list of 2-line text pages for the given employee type."""
        pages = []
        name = employee.getName()
        pos = employee.getPosition()
        avail = employee.getAvailability()
        phone = employee.getPhone()

        # Page 0 is common identity and availability tag
        page0_line0 = self._formatLine(name)
        page0_line1 = self._formatLine(f"[{avail[:4]}] {pos}")
        pages.append((page0_line0, page0_line1))

        if isinstance(employee, Faculty):
            # Page 1: Office Hours
            page1_line0 = self._formatLine("Office Hours:")
            page1_line1 = self._formatLine(employee.getOfficeHours())
            pages.append((page1_line0, page1_line1))

            # Page 2: Courses
            page2_line0 = self._formatLine("Courses:")
            course_str = ", ".join(employee.getCourses()) if employee.getCourses() else "None"
            page2_line1 = self._formatLine(course_str)
            pages.append((page2_line0, page2_line1))

        else:
            # Page 1: Office Phone for Staff, Students, and Administrators
            page1_line0 = self._formatLine("Office Phone:")
            page1_line1 = self._formatLine(phone)
            pages.append((page1_line0, page1_line1))

        return pages

    def showEmployee(self, employee):
        """
        Render the current page of the employee on the LCD display.

        Parameters:
        ----------
        employee : Employee
            The active employee instance to display
        """
        if not employee:
            return

        pages = self._getPagesForEmployee(employee)
        if self._pageIndex >= len(pages):
            self._pageIndex = 0

        line0, line1 = pages[self._pageIndex]
        Log.i(f"LCD Page {self._pageIndex}: ['{line0}', '{line1}']")

        if self._display:
            try:
                self._display.showText(line0, row=0, col=0)
                self._display.showText(line1, row=1, col=0)
            except Exception as e:
                Log.e(f"Error updating LCD display: {e}")

    def nextPage(self, employee):
        """
        Advance to the next display page for the employee and refresh the LCD.

        Parameters:
        ----------
        employee : Employee
            The active employee instance
        """
        if not employee:
            return

        pages = self._getPagesForEmployee(employee)
        if len(pages) > 1:
            self._pageIndex = (self._pageIndex + 1) % len(pages)
            self.showEmployee(employee)

    def resetPage(self):
        """Reset display page index back to 0 (first page)."""
        self._pageIndex = 0
        Log.i("NamePlateView: Page index reset to 0")


if __name__ == "__main__":
    Log.i("Starting NamePlateView unit tests")

    class MockDisplay:
        def __init__(self):
            self.lines = ["", ""]
        def showText(self, text, row=0, col=0):
            self.lines[row] = text

    mock = MockDisplay()
    view = NamePlateView(mock)

    faculty = Faculty("Dr. Turing", "555-1234", "Professor", ["CS101", "CS240"], "MWF 10-12")
    view.showEmployee(faculty)
    assert len(mock.lines[0]) == 16, f"Line 0 length is {len(mock.lines[0])}"
    assert len(mock.lines[1]) == 16, f"Line 1 length is {len(mock.lines[1])}"

    # Advance through pages
    view.nextPage(faculty)
    assert "Office Hours:" in mock.lines[0]
    view.nextPage(faculty)
    assert "Courses:" in mock.lines[0]
    view.resetPage()
    assert view._pageIndex == 0

    Log.i("Testing complete - NamePlateView tests passed")

