import serial
import serial.tools.list_ports
import sys
import threading
import time


class Colors:
    """Класс с ANSI кодами цветов"""
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'


class ArduinoCommunicator:
    def __init__(self):
        self.ser = None
        self.running = False
        self.read_thread = None

    def list_ports(self):
        """Получить список доступных COM портов"""
        print(f"\n{Colors.BLUE}{Colors.BOLD}Доступные последовательные порты:{Colors.END}")
        ports = serial.tools.list_ports.comports()

        if not ports:
            print(f"{Colors.RED}Не найдено доступных последовательных портов!{Colors.END}")
            return []

        for i, port in enumerate(ports, 1):
            print(f"{Colors.CYAN}{i}. {port.device} - {port.description}{Colors.END}")

        return ports

    def connect_to_port(self, port_index, ports_list, baudrate=9600):
        """Подключиться к выбранному порту"""
        try:
            if port_index < 1 or port_index > len(ports_list):
                print(f"{Colors.RED}Неверный номер порта!{Colors.END}")
                return False

            selected_port = ports_list[port_index - 1]
            print(f"{Colors.BLUE}Подключаемся к {selected_port.device}...{Colors.END}")

            # Открываем соединение
            self.ser = serial.Serial(
                port=selected_port.device,
                baudrate=baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1,
                xonxoff=False,
                rtscts=False,
                dsrdtr=False
            )

            # Даем время на установку соединения
            time.sleep(2)

            if self.ser.is_open:
                print(f"{Colors.GREEN}Успешно подключено к {selected_port.device}{Colors.END}")
                return True
            else:
                print(f"{Colors.RED}Не удалось открыть порт!{Colors.END}")
                return False

        except serial.SerialException as e:
            print(f"{Colors.RED}Ошибка подключения: {e}{Colors.END}")
            return False
        except Exception as e:
            print(f"{Colors.RED}Неожиданная ошибка: {e}{Colors.END}")
            return False

    def read_from_serial(self):
        """Поток для чтения данных из порта"""
        while self.running and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    # Убираем strip() чтобы сохранить пробелы
                    data = self.ser.readline().decode('utf-8')
                    if data:
                        # Выводим данные от Arduino зеленым цветом
                        print(f"{Colors.GREEN}Arduino: {data}{Colors.END}", end='')
            except serial.SerialException:
                break
            except UnicodeDecodeError:
                print(f"{Colors.RED}Ошибка декодирования данных{Colors.END}")
            except Exception as e:
                print(f"{Colors.RED}Ошибка чтения: {e}{Colors.END}")
                break
            time.sleep(0.01)

    def send_command(self, command):
        """Отправить команду в порт"""
        if not self.ser or not self.ser.is_open:
            print(f"{Colors.RED}Порт не открыт!{Colors.END}")
            return False

        try:
            # Добавляем символ новой строки, если его нет
            if not command.endswith('\n'):
                command += '\n'

            self.ser.write(command.encode('utf-8'))
            self.ser.flush()

            # Показываем отправленную команду желтым цветом
            print(f"{Colors.YELLOW}Вы: {command}{Colors.END}", end='')
            return True
        except serial.SerialException as e:
            print(f"{Colors.RED}Ошибка отправки: {e}{Colors.END}")
            return False

    def start_communication(self):
        """Запустить общение с Arduino"""
        if not self.ser or not self.ser.is_open:
            print(f"{Colors.RED}Сначала подключитесь к порту!{Colors.END}")
            return

        self.running = True
        self.read_thread = threading.Thread(target=self.read_from_serial)
        self.read_thread.daemon = True
        self.read_thread.start()

        print(f"\n{Colors.BLUE}{Colors.BOLD}Общение с Arduino начато!{Colors.END}")
        print(f"{Colors.CYAN}Команды:{Colors.END}")
        print(f"  {Colors.YELLOW}'quit'{Colors.END} - выход из программы")
        print(f"  {Colors.YELLOW}'disconnect'{Colors.END} - отключиться от порта")
        print(f"  {Colors.YELLOW}Любой другой текст{Colors.END} - отправить команду Arduino")
        print(f"{Colors.BLUE}{'-' * 50}{Colors.END}")

        try:
            while self.running:
                # Ввод пользователя синим цветом
                user_input = input(f"{Colors.BLUE}Введите команду: {Colors.END}")

                if user_input.lower() == 'quit':
                    break
                elif user_input.lower() == 'disconnect':
                    break
                elif user_input:
                    self.send_command(user_input)

        except KeyboardInterrupt:
            print(f"\n{Colors.YELLOW}Прервано пользователем{Colors.END}")
        finally:
            self.disconnect()

    def disconnect(self):
        """Корректно отключиться от порта"""
        self.running = False

        if self.read_thread and self.read_thread.is_alive():
            self.read_thread.join(timeout=1.0)

        if self.ser and self.ser.is_open:
            try:
                # Очищаем буферы
                self.ser.reset_input_buffer()
                self.ser.reset_output_buffer()
                # Закрываем порт
                self.ser.close()
                print(f"{Colors.BLUE}Соединение с портом разорвано{Colors.END}")
            except serial.SerialException as e:
                print(f"{Colors.RED}Ошибка при закрытии порта: {e}{Colors.END}")

        self.ser = None

    def cleanup(self):
        """Очистка ресурсов"""
        self.disconnect()


def main():
    communicator = ArduinoCommunicator()

    try:
        # Получаем список портов
        ports = communicator.list_ports()
        if not ports:
            return

        # Выбираем порт
        try:
            choice = int(input(f"\n{Colors.BLUE}Выберите номер порта для подключения: {Colors.END}"))
        except ValueError:
            print(f"{Colors.RED}Пожалуйста, введите число!{Colors.END}")
            return

        # Подключаемся
        if communicator.connect_to_port(choice, ports):
            # Начинаем общение
            communicator.start_communication()

    except Exception as e:
        print(f"{Colors.RED}Критическая ошибка: {e}{Colors.END}")
    finally:
        # Гарантированно очищаем ресурсы
        communicator.cleanup()
        print(f"{Colors.MAGENTA}Программа завершена.{Colors.END}")


if __name__ == "__main__":
    main()