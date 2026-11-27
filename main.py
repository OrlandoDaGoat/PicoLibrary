from Net import Net
from Keypad import Keypad
from Displays import LCDDisplay
from LightStrip import LightStrip
from Buzzer import PassiveBuzzer
from Log import Log, WARN
from CRMModel import CRMModel
from CRMView import CRMView
from CRMController import CRMController

SSID = ''
PASSWORD = ''


def main():
    Log.level = WARN
    print('=== IoT CRM Starting: Option B ===')
    lcd = LCDDisplay(sda=0, scl=1)
    strip = LightStrip(pin=14, numleds=8, brightness=0.5)
    buzzer = PassiveBuzzer(pin=15)
    keypad = Keypad(row_pins=[12, 11, 10, 9], col_pins=[8, 7, 6, 5])
    view = CRMView(lcd, strip, buzzer)
    view.clearColor()
    view.show('CRM System', 'Connecting WiFi')
    net = Net()
    try:
        net.connect(SSID, PASSWORD)
        print('WiFi connected:', net.getLocalIp())
        model = CRMModel(net)
        controller = CRMController(model, view, keypad)
        controller.start()
        controller.run()
    except KeyboardInterrupt:
        print('CRM stopped')
    except Exception as error:
        print('CRM error:', error)
        view.show('CRM error', 'See console')
        buzzer.beep(250, 300)
    finally:
        view.stopSound()
        view.clearColor()


if __name__ == '__main__':
    main()
