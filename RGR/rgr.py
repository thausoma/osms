import os
import numpy as np
import matplotlib.pyplot as plt

# параметры (по журналу 24 вариант)

N = 10 # отсчёты за бит

# CRC G = x^7 +   x^5 + x^4 + x^3 + x^2
G_POLY = [1,  0,  1,    1,    1,    1,   0, 0]
M = len(G_POLY) - 1  # длина CRC

# Голд x = 24 = 11000, y = 24 + 7 = 31 = 11111
X_START = [1, 1, 0, 0, 0]
Y_START = [1, 1, 1, 1, 1]

# отводы Голда
TAP_X = (2, 5)
TAP_Y = (2, 5)
GOLD_LEN = 31

PLOTS_DIR = "../media/plots"


# функция график, чтобы не рисовать каждый раз
def draw(curves, title, xlabel, ylabel, zones=None, step=False, filename=None):
    plt.figure(figsize=(11, 5))

    for label, x, y in curves:
        if step:
            plt.step(x, y, where="post", label=label)
        else:
            plt.plot(x, y, label=label)

    if zones is not None:
        top = plt.gca().get_xaxis_transform()
        for start, end, label in zones:
            plt.axvline(start, color="black", linestyle="--", linewidth=1)
            plt.text((start + end) / 2, 1.01, label, transform=top,
                     ha="center", va="bottom")
        plt.axvline(zones[-1][1], color="black", linestyle="--", linewidth=1)

    plt.title(title, pad=25)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.grid(True, alpha=0.3)
    plt.legend(loc="best")
    plt.tight_layout()

    if filename is not None:
        os.makedirs(PLOTS_DIR, exist_ok=True)
        plt.savefig(os.path.join(PLOTS_DIR, filename), dpi=150)


def frame_zones(offset, scale, data_len):
    gold_end = offset + GOLD_LEN * scale
    data_end = gold_end + data_len * scale
    crc_end = data_end + M * scale
    return [
        (offset, gold_end, "Голд"),
        (gold_end, data_end, "Данные"),
        (data_end, crc_end, "CRC"),
    ]


# ascii -> биты
def ascii_to_bits(text):
    bits = []
    for char in text:
        code = ord(char) # номер в таблице
        for i in range(7, -1, -1):
            bit = (code >> i) & 1
            bits.append(bit)
    return bits

# биты -> ascii
def bits_to_ascii(bits):
    text = ""
    for start in range(0, len(bits), 8):
        byte = bits[start:start + 8]
        code = 0
        for bit in byte:
            code = code * 2 + bit # сборка числа
        text = text + chr(code)
    return text

# определяем порог по среднему значению отсчетов
def estimate_threshold(rx, preamble_bits, n):
    ones = []
    zeros = []
    for i in range(len(preamble_bits)):
        block = rx[i * n:(i + 1) * n]
        if preamble_bits[i] == 1:
            ones.extend(block)
        else:
            zeros.extend(block)
    level_1 = np.mean(ones)
    level_0 = np.mean(zeros)
    return level_0, level_1, (level_0 + level_1) / 2

# CRC
def divide(bits, poly): # XOR бита к полиному, возвращаем остаток M бит
    work = list(bits)
    steps = len(work) - len(poly) + 1
    for i in range(steps):
        if work[i] == 1:
            for j in range(len(poly)):
                work[i + j] = work[i + j] ^ poly[j]
    return work[-(len(poly) - 1):]


def make_crc(bits, poly):
    padded = bits + [0] * (len(poly) - 1)
    return divide(padded, poly)


def crc_has_error(bits_with_crc, poly):
    remainder = divide(bits_with_crc, poly)
    return 1 in remainder # любая единица - ошибка


# Голд
def gold_sequence(x_start, y_start, tap_x, tap_y, length):
    x = list(x_start)
    y = list(y_start)
    seq = []
    for _ in range(length):
        out = x[4] ^ y[4]
        seq.append(out)

        new_x = x[tap_x[0] - 1] ^ x[tap_x[1] - 1]
        new_y = y[tap_y[0] - 1] ^ y[tap_y[1] - 1]

        x = [new_x] + x[:4]
        y = [new_y] + y[:4]
    return seq


def check_gold_properties(seq):
    n = len(seq)


    ones = sum(seq)                                                                                         # балансированность
    zeros = n - ones                                                                                        #
    ok1 = abs(ones - zeros) <= 1                                                                            #
    print(f"  Сбалансированность: единиц {ones}, нулей {zeros} -> "f"{'выполнено' if ok1 else 'сломано'}")  #

    run_lengths = []                                                            # цикличность
    current = 1                                                                 #    
    for i in range(1, n):                                                       #
        if seq[i] == seq[i - 1]:                                                #
            current += 1                                                        #
        else:                                                                   #
            run_lengths.append(current)                                         #
            current = 1                                                         #
    run_lengths.append(current)                                                 #
    total = len(run_lengths)                                                    #
    share1 = 100 * run_lengths.count(1) / total                                 #
    share2 = 100 * run_lengths.count(2) / total                                 #
    ok2 = abs(share1 - 50) < 10                                                 #
    print(f"  Цикличность: серий всего {total}, длины 1: {share1:.0f}%, "f"длины 2: {share2:.0f}% -> {'выполнено' if ok2 else 'сломано'}")

    max_side = 0                                                                        # корелляция
    for shift in range(1, n):                                                           #
        matches = 0                                                                     #
        for i in range(n):                                                              #
            if seq[i] == seq[(i + shift) % n]:                                          #
                matches += 1                                                            #
        r = (2 * matches - n) / n                                                       #
        if abs(r) > abs(max_side):                                                      #
            max_side = r                                                                #
    ok3 = abs(max_side - (-1 / n)) < 0.1                                                #
    print(f"  Корреляция: R(0) = 1, макс. боковой лепесток = {max_side:.4f} "f"(идеал {-1 / n:.4f}) -> {'выполнено' if ok3 else 'сломано'}")               #


# апсемпл (каждый бит по n)
def upsample(bits, n):
    samples = []
    for bit in bits:
        for _ in range(n):
            samples.append(bit)
    return np.array(samples, dtype=float)


def correlation_receiver(rx, preamble_bits, n):
    reference = upsample(preamble_bits, n)
    ref_centered = reference - np.mean(reference)
    ref_norm = np.sqrt(np.sum(ref_centered ** 2))

    positions = len(rx) - len(reference) + 1
    corr = np.zeros(positions)
    for pos in range(positions):
        window = rx[pos:pos + len(reference)]
        window_centered = window - np.mean(window)
        window_norm = np.sqrt(np.sum(window_centered ** 2))

        if window_norm == 0:
            corr[pos] = 0
        else:
            r = np.dot(window_centered, ref_centered) / (window_norm * ref_norm)
            corr[pos] = max(r, 0)

    start = int(np.argmax(corr))
    return start, corr


def decide_bits(samples, n, threshold): #
    bits = []
    count = len(samples) // n 
    for i in range(count):
        block = samples[i * n:(i + 1) * n]
        average = np.sum(block) / n
        if average > threshold:
            bits.append(1)
        else:
            bits.append(0)
    return bits


def spectrum(signal, nfft):
    """Амплитудный спектр. Возвращает (частоты, амплитуды)."""
    amps = np.abs(np.fft.rfft(signal, n=nfft)) / len(signal)
    freqs = np.fft.rfftfreq(nfft)
    return freqs, amps


def main():

    print("ЗАДАНИЕ 1. \n") ##############################################################
    while True:
        name = input("Введите имя и фамилию латиницей: ").strip()
        if len(name) > 0 and all(ord(c) < 128 for c in name):
            break
        print("ascii only")

    print("ЗАДАНИЕ 2. ascii \n") ##############################################################
    data_bits = ascii_to_bits(name)
    L = len(data_bits)
    print(f"\nL = {L} бит")
    print("Биты данных:", "".join(str(b) for b in data_bits))
    draw([("Биты данных", range(L), data_bits)],
         "Битовая последовательность данных", "Номер бита", "Значение",
         step=True, filename="1_data_bits.png")

    print("ЗАДАНИЕ 3. crc \n") ##############################################################
    crc_bits = make_crc(data_bits, G_POLY)
    print("CRC =", "".join(str(b) for b in crc_bits), f"(M = {M} бит)")
    data_crc = data_bits + crc_bits

    print("ЗАДАНИЕ 4. Gold\n") ##############################################################
    gold = gold_sequence(X_START, Y_START, TAP_X, TAP_Y, GOLD_LEN)
    print("\nПоследовательность Голда:", "".join(str(b) for b in gold))
    print("Проверка свойств:")
    check_gold_properties(gold)

    frame = gold + data_crc# Голд + данные + CRC
    total_bits = len(frame)
    print(f"\nДлина кадра: {total_bits} бит (L+M+G = {L}+{M}+{GOLD_LEN})")
    draw([("Кадр", range(total_bits), frame)], "Кадр: синхропоследовательность + данные + CRC", "Номер бита", "Значение", zones=frame_zones(0, 1, L), step=True, filename="2_frame.png")

    print("ЗАДАНИЕ 5. биты -> отсчёты\n") ##############################################################
    signal_tx = upsample(frame, N)
    print(f"Длина сигнала: {len(signal_tx)} отсчётов (N = {N})")
    draw([("Сигнал", range(len(signal_tx)), signal_tx)], "Сигнал после преобразования в отсчёты", "Номер отсчёта", "Амплитуда", zones=frame_zones(0, N, L), filename="3_upsampled.png")

    print("ЗАДАНИЕ 6. вставка в нулевой массив\n") ##############################################################
    max_shift = len(signal_tx)
    while True:
        text = input(f"\nВведите сдвиг (0...{max_shift}): ")
        if text.isdigit() and 0 <= int(text) <= max_shift:
            shift = int(text)
            break
        print("Некорректное значение.")

    signal = np.zeros(2 * len(signal_tx))
    signal[shift:shift + len(signal_tx)] = signal_tx
    draw([("Signal", range(len(signal)), signal)], f"Массив Signal (сдвиг {shift})", "Номер отсчёта", "Амплитуда", zones=frame_zones(shift, N, L), filename="4_signal.png")

    print("ЗАДАНИЕ 7. шум\n") ##############################################################
    while True:
        try:
            sigma = float(input("Введите sigma шума (например 0.5): "))
            break
        except ValueError:
            print("Нужно число.")

    noise = np.random.normal(0, sigma, len(signal))
    received = signal + noise
    draw([("Принятый сигнал", range(len(received)), received)], f"Зашумлённый сигнал (sigma = {sigma})", "Номер отсчёта", "Амплитуда", zones=frame_zones(shift, N, L), filename="5_noisy.png")

    print("ЗАДАНИЕ 8. корелляционный приём\n") ##############################################################
    start, corr = correlation_receiver(received, gold, N)
    print(f"\nСинхросигнал найден с отсчёта {start} (на самом деле {shift})")
    draw([("Корреляция", range(len(corr)), corr)], "Результат корреляционного приёма", "Номер отсчёта", "Корреляция", filename="6_correlation.png")

    rx = received[start:] # отброс всего до синхросигнала

    print("ЗАДАНИЕ 9. решения по отчётам\n") ##############################################################
    rx = rx[:N * total_bits] # отброс лишних отчетов
    level_0, level_1, threshold = estimate_threshold(rx, gold, N)
    rx_bits = decide_bits(rx, N, threshold)
    print(f"Уровни по преамбуле: 0 -> {level_0:.3f}, 1 -> {level_1:.3f}, порог P = {threshold:.3f}")
    print(f"Принято бит: {len(rx_bits)}")

    print("ЗАДАНИЕ 10. убрали синхру\n") ##############################################################
    rx_bits = rx_bits[GOLD_LEN:]

    print("ЗАДАНИЕ 11. CRC check\n") ##############################################################
    if crc_has_error(rx_bits, G_POLY):
        print("CRC: ОБНАРУЖЕНА ОШИБКА, пакет повреждён.")
        return_text_ok = False
    else:
        print("CRC: ошибок нет.")
        return_text_ok = True

    print("ЗАДАНИЕ 12. ascii декод\n") ##############################################################
    if return_text_ok:
        rx_data = rx_bits[:-M] # отброс CRC
        print("Принятый текст:", bits_to_ascii(rx_data))
    else:
        rx_data = rx_bits[:-M]
        print("Декодирование ошибочно, текст не восстановился:", bits_to_ascii(rx_data))

    print("ЗАДАНИЕ 13. спектры\n") ##############################################################
    nfft = 16384
    f_tx, a_tx = spectrum(signal, nfft)
    f_rx, a_rx = spectrum(received, nfft)
    draw([("Передаваемый", f_tx, a_tx), ("Принимаемый (с шумом)", f_rx, a_rx)], "Спектры передаваемого и принимаемого сигналов", "Нормированная частота", "Амплитуда", filename="7_spectrum_tx_rx.png")

    curves = []
    for n_sym, kind in [(N // 5, "короткие"), (N, "средние"), (N * 5, "длинные")]:
        sig = upsample(frame, n_sym)
        f, a = spectrum(sig, nfft)
        curves.append((f"{kind} символы (N = {n_sym})", f, a))
    draw(curves, "Спектры при разной длительности символа", "Нормированная частота", "Амплитуда", filename="8_spectrum_N.png")

    plt.show()


main()