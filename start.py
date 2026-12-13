import os
import sys

from kareiz import main


if __name__ == '__main__':
    print('KareIz 0.1.0')
    print('1  Demo')
    print('2  Sistem / System (60 s)')
    print('3  Oyun + sistem / Game + system')
    print('4  PresentMon CSV')
    choice = input('> ').strip()
    if choice == '1':
        args = ['--demo']
    elif choice == '2':
        args = ['--seconds', '60']
    elif choice == '3':
        args = ['--pid', input('Oyun PID / Game PID > ').strip(),
                '--seconds', input('Saniye / Seconds [60] > ').strip() or '60']
    elif choice == '4':
        args = ['--csv', input('CSV > ').strip().strip('"')]
    else:
        raise SystemExit(1)
    sys.argv[1:] = args
    try:
        os.startfile(str(main()))
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc))
