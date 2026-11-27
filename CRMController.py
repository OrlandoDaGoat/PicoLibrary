import utime


class CRMController:
    MULTITAP = {'2':'ABC', '3':'DEF', '4':'GHI', '5':'JKL', '6':'MNO', '7':'PQRS', '8':'TUV', '9':'WXYZ', '0':' '}

    def __init__(self, model, view, keypad):
        self.model = model
        self.view = view
        self.keypad = keypad
        self.state = 'customers'
        self.parent = 'customers'
        self.customer_index = 0
        self.result_index = 0
        self.contact_index = 0
        self.activity_index = 0
        self.results = []
        self.query = ''
        self.pending_key = None
        self.pending_index = 0
        self.raw_key = None
        self.stable_key = None
        self.changed_at = utime.ticks_ms()

    def start(self):
        self.view.show('Loading CRM...', 'Please wait')
        print('CRMController -> CRMModel.loadCustomers')
        self.model.loadCustomers()
        self.showTransition("Customers")
        self.render()

    def render(self):
        print('CRMController -> CRMView:', self.state)
        if self.state in ('customers', 'results'):
            results = self.state == 'results'
            records = self.results if results else self.model.customers
            index = self.result_index if results else self.customer_index
            if records:
                self.view.showCustomer(records[index], index, len(records), results)
            else:
                self.view.show('No results' if results else 'No customers', '0 Back' if results else '* Search')
        elif self.state == 'selected':
            self.view.showSummary(self.model.selected_customer, len(self.model.contacts), len(self.model.activities))
        elif self.state == 'contacts':
            if self.model.contacts:
                self.view.showContact(self.model.contacts[self.contact_index])
            else:
                self.view.show('No contacts', '0 Back')
        elif self.state == 'activities':
            if self.model.activities:
                self.view.showActivity(self.model.activities[self.activity_index])
            else:
                self.view.show('No activities', '0 Back')

    def navigate(self, step):
        if self.state == 'customers' and self.model.customers:
            self.customer_index = (self.customer_index + step) % len(self.model.customers)
        elif self.state == 'results' and self.results:
            self.result_index = (self.result_index + step) % len(self.results)
        elif self.state == 'contacts' and self.model.contacts:
            self.contact_index = (self.contact_index + step) % len(self.model.contacts)
        elif self.state == 'activities' and self.model.activities:
            self.activity_index = (self.activity_index + step) % len(self.model.activities)
        else:
            return
        self.render()
        self.view.sound('navigation')

    def selectCustomer(self):
        records = self.results if self.state == 'results' else self.model.customers
        if not records:
            return
        index = self.result_index if self.state == 'results' else self.customer_index
        customer = records[index]
        self.view.stopSound()
        self.view.show('Loading details', customer.name)
        print('CRMController -> CRMModel.selectCustomer:', customer.name)
        try:
            self.model.selectCustomer(customer)
        except Exception as error:
            print('Selection error:', error)
            self.view.show('API error', 'Try again')
            self.view.sound('error')
            utime.sleep_ms(700)
            self.render()
            return
        self.parent = self.state
        self.state = 'selected'
        self.contact_index = 0
        self.activity_index = 0
        count = len(self.model.activities)
        self.view.showActivityColor(count)
        self.render()
        self.view.sound('success' if count else 'warning')

    def showTransition(self, destination):
        self.view.stopSound()
        if destination == "Customers":
            self.view.show("Customer Base", "")
        else:
            self.view.show("Loading", destination + "...")
        utime.sleep_ms(1000)

    def back(self):
        previous = self.state
        if self.state in ('contacts', 'activities'):
            self.state = 'selected'
        elif self.state == 'selected':
            self.state = self.parent
            self.model.clearSelection()
            self.view.clearColor()
        elif self.state in ('search', 'results'):
            self.state = 'customers'
            self.results = []
        else:
            return
        if self.state == 'customers' and previous != 'customers':
            self.showTransition('Customers')
        self.render()
        self.view.sound('navigation')

    def openSearch(self):
        self.state = 'search'
        self.query = ''
        self.pending_key = None
        self.pending_index = 0
        self.view.showSearch('', '', True)

    def candidate(self):
        if self.pending_key is None:
            return ''
        return self.MULTITAP[self.pending_key][self.pending_index]

    def handleSearch(self, key):
        if key == '*':
            if self.pending_key is not None:
                self.pending_key = None
            elif self.query:
                self.query = self.query[:-1]
            else:
                self.back()
                return
        elif key in self.MULTITAP:
            if self.pending_key == key:
                self.pending_index = (self.pending_index + 1) % len(self.MULTITAP[key])
            else:
                self.pending_key = key
                self.pending_index = 0
        elif key == '#':
            if self.pending_key is not None:
                self.query += self.candidate()
                self.pending_key = None
            elif self.query.strip():
                self.results = self.model.searchCustomers(self.query)
                self.result_index = 0
                self.state = 'results'
                self.render()
                self.view.sound('success' if self.results else 'warning')
                return
        else:
            return
        self.view.showSearch(self.query, self.candidate(), True)
        self.view.sound('navigation')

    def goHome(self):
        if self.state == 'customers':
            return
        self.model.clearSelection()
        self.view.clearColor()
        self.state = 'customers'
        self.parent = 'customers'
        self.results = []
        self.result_index = 0
        self.showTransition('Customers')
        self.render()
        self.view.sound('navigation')

    def handleKey(self, key):
        print('Keypad -> CRMController:', key, '|', self.state)
        if self.state == 'search':
            self.handleSearch(key)
        elif key == '5':
            self.goHome()
        elif key == '0':
            self.back()
        elif key == '9':
            self.navigate(1)
        elif key == '7':
            self.navigate(-1)
        elif self.state in ('customers', 'results'):
            if key == '#':
                self.selectCustomer()
            elif key == '*':
                self.openSearch()
        elif self.state in ('selected', 'contacts', 'activities') and key in ('1', '3'):
            destination = 'contacts' if key == '1' else 'activities'
            if self.state == destination:
                return
            self.showTransition('Contacts' if key == '1' else 'Activities')
            self.state = destination
            self.render()
            self.view.sound('navigation')

    def run(self):
        while True:
            key = self.keypad.scanKey(delay=0)
            now = utime.ticks_ms()
            if key != self.raw_key:
                self.raw_key = key
                self.changed_at = now
            elif key != self.stable_key and utime.ticks_diff(now, self.changed_at) >= 20:
                self.stable_key = key
                if key is not None:
                    self.handleKey(key)
            if self.state == 'search':
                self.view.showSearch(self.query, self.candidate(), (now // 500) % 2 == 0)
            else:
                self.view.update()
            utime.sleep_ms(5)
