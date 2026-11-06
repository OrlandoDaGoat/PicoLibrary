"""
# Employee.py
# Domain model classes for the Dynamic Office Nameplate System
# Author: Orlando
"""

from Log import *
from Calendar import Calendar


class Employee:
    """
    Base model class representing a university employee on the dynamic nameplate.

    Parameters:
    ----------
    name : str
        Full name of the employee
    phone : str
        Office extension or phone number
    position : str
        Job title or department role
    availability : str, optional
        Current availability status (default: 'Available')

    Examples:
    ---------
    1. emp = Employee("Jane Doe", "555-0100", "Coordinator")
       emp.cycleAvailability()
    """

    AVAILABILITY_STATES = ["Available", "Away", "Busy"]

    def __init__(self, name, phone, position, availability='Available'):
        self._name = str(name)
        self._phone = str(phone)
        self._position = str(position)
        self._available = availability if availability in self.AVAILABILITY_STATES else 'Available'
        Log.i(f"Employee created: {self._name} ({self._position}) - {self._available}")

    def cycleAvailability(self):
        """
        Cycle the employee's availability between Available, Away, and Busy.
        """
        try:
            curr_idx = self.AVAILABILITY_STATES.index(self._available)
            next_idx = (curr_idx + 1) % len(self.AVAILABILITY_STATES)
            self._available = self.AVAILABILITY_STATES[next_idx]
        except ValueError:
            self._available = self.AVAILABILITY_STATES[0]
        Log.i(f"{self._name} availability changed to {self._available}")

    def getAvailability(self):
        """
        Get the current availability status.

        Returns:
        -------
        str
            Availability status string ('Available', 'Away', or 'Busy')
        """
        return self._available

    def getName(self):
        """
        Get the employee's full name.

        Returns:
        -------
        str
            Employee name
        """
        return self._name

    def getPhone(self):
        """
        Get the employee's contact phone number.

        Returns:
        -------
        str
            Phone number
        """
        return self._phone

    def getPosition(self):
        """
        Get the employee's position or job title.

        Returns:
        -------
        str
            Position string
        """
        return self._position


class Staff(Employee):
    """
    Represents a general university staff member.
    Inherits all core employee profile and availability behaviors.
    """
    pass


class StudentWorker(Employee):
    """
    Represents a student worker employed in the university office.
    Inherits all core employee profile and availability behaviors.
    """
    pass


class Faculty(Employee):
    """
    Represents an academic faculty member with teaching courses and office hours.

    Parameters:
    ----------
    name : str
        Full name of the faculty member
    phone : str
        Office phone number
    position : str
        Faculty title (e.g., 'Assistant Professor')
    courses : list
        List of course code strings currently taught
    officeHours : str
        Formatted office hours string

    Examples:
    ---------
    1. prof = Faculty("Dr. Smith", "555-0102", "Professor", ["CS101", "CS240"], "MWF 10-12")
       courses = prof.getCourses()
    """

    def __init__(self, name, phone, position, courses, officeHours):
        super().__init__(name, phone, position, availability='Available')
        self._courses = list(courses) if courses else []
        self._officeHours = str(officeHours)
        Log.i(f"Faculty created: {self._name}, Courses: {self._courses}, Hours: {self._officeHours}")

    def getCourses(self):
        """
        Get the list of courses taught by this faculty member.

        Returns:
        -------
        list
            List of course codes
        """
        return self._courses

    def getOfficeHours(self):
        """
        Get the scheduled office hours for this faculty member.

        Returns:
        -------
        str
            Office hours description
        """
        return self._officeHours


class Administrator(Employee):
    """
    Represents an administrator whose availability is automatically driven
    by a simulated calendar schedule. Manual availability cycling is disabled.

    Parameters:
    ----------
    name : str
        Full name of the administrator
    phone : str
        Office phone number
    position : str
        Administrative title (e.g., 'Department Dean')
    calendar : Calendar
        Calendar instance containing the administrator's schedule

    Examples:
    ---------
    1. cal = Calendar(["Available", "Busy"])
       admin = Administrator("Dean Smith", "555-0103", "Dean", cal)
       status = admin.getAvailability()
    """

    def __init__(self, name, phone, position, calendar):
        super().__init__(name, phone, position, availability='Available')
        self._calendar = calendar
        Log.i(f"Administrator created: {self._name} linked to Calendar")

    def getAvailability(self):
        """
        Query the simulated calendar for the current scheduled availability.

        Returns:
        -------
        str
            Current status string from the linked Calendar
        """
        return self._calendar.getCurrentStatus()

    def cycleAvailability(self):
        """
        Manual availability change is not permitted for Administrators.
        Logs notice and leaves availability governed by the calendar.
        """
        Log.i(f"Cannot cycle availability for Administrator {self._name}: governed by Calendar")


if __name__ == "__main__":
    Log.i("Starting Employee unit tests")

    # 1. Test Staff
    staff = Staff("Alice Green", "555-1001", "Office Manager")
    assert staff.getName() == "Alice Green"
    assert staff.getAvailability() == "Available"
    staff.cycleAvailability()
    assert staff.getAvailability() == "Away"
    staff.cycleAvailability()
    assert staff.getAvailability() == "Busy"
    staff.cycleAvailability()
    assert staff.getAvailability() == "Available"

    # 2. Test StudentWorker
    student = StudentWorker("Bob Dylan", "555-1002", "Lab Assistant")
    assert student.getPosition() == "Lab Assistant"

    # 3. Test Faculty
    faculty = Faculty("Dr. Turing", "555-1003", "Professor", ["CS101", "CS240"], "MWF 10-12")
    assert faculty.getCourses() == ["CS101", "CS240"]
    assert faculty.getOfficeHours() == "MWF 10-12"

    # 4. Test Administrator
    cal = Calendar(["Busy", "Away"])
    admin = Administrator("Dean Evans", "555-1004", "Dean", cal)
    initial_avail = admin.getAvailability()
    assert initial_avail in ["Busy", "Away"]
    admin.cycleAvailability()
    # Availability should not be changed by cycleAvailability
    assert admin.getAvailability() == initial_avail

    Log.i("Testing complete - Employee tests passed")

