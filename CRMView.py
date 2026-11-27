import utime
from Lights import RED, YELLOW, GREEN, BLUE, BLACK


class CRMView:
    def __init__(self, lcd, strip, buzzer):
        self.lcd = lcd
        self.strip = strip
        self.buzzer = buzzer
        self.lines = ('', '')
        self.rendered = [None, None]
        self.started = utime.ticks_ms()
        self.tone_start = None
        self.tone_duration = 0

    def show(self, top, bottom):
        self.lines = (str(top), str(bottom))
        self.started = utime.ticks_ms()
        self.update()

    def writeLine(self, row, text):
        text = (text + " " * 16)[:16]
        if self.rendered[row] != text:
            self.lcd.showText(text, row=row, col=0)
            self.rendered[row] = text

    def update(self):
        now = utime.ticks_ms()
        elapsed = utime.ticks_diff(now, self.started)
        for row in range(2):
            line = self.lines[row]
            if len(line) > 16:
                padded = line + '   '
                offset = max(0, (elapsed - 1000) // 450) % len(padded)
                line = (padded + padded)[offset:offset + 16]
            self.writeLine(row, line)
        if self.tone_start is not None and utime.ticks_diff(now, self.tone_start) >= self.tone_duration:
            self.buzzer.stop()
            self.tone_start = None

    def showSearch(self, confirmed, candidate, blink):
        text = confirmed + (candidate if candidate else ('_' if blink else ' '))
        self.lines = ('System Search', text[-16:])
        self.update()

    def showCustomer(self, customer, index, total, results=False):
        self.show(customer.name, '{} {}/{}'.format('Result' if results else 'Customer', index + 1, total))

    def showSummary(self, customer, contacts, activities):
        self.show(customer.name, 'C:{} A:{}'.format(contacts, activities))

    def showContact(self, contact):
        self.show(contact.name, contact.title)

    def showActivity(self, activity):
        self.show(activity.name, activity.activity_type)

    def showActivityColor(self, count):
        color = RED if count == 0 else YELLOW if count <= 2 else GREEN if count <= 5 else BLUE
        self.strip.setColor(color)

    def clearColor(self):
        self.strip.setColor(BLACK)

    def sound(self, kind):
        tones = {'navigation': (1000, 35), 'success': (1600, 120), 'warning': (450, 220), 'error': (250, 300)}
        tone, duration = tones[kind]
        self.buzzer.play(tone)
        self.tone_start = utime.ticks_ms()
        self.tone_duration = duration

    def stopSound(self):
        self.buzzer.stop()
        self.tone_start = None
