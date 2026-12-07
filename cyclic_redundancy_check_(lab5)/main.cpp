#include <iostream>
#include <vector>
#include <cstdlib>
using namespace std;


const vector<int> POLYNOMIAL = {1, 0, 1, 1, 1, 1, 0, 0};

int crcLength() {
    return (int)POLYNOMIAL.size() - 1;
}

vector<int> makePacket(int length) {
    vector<int> data(length);
    for (int i = 0; i < length; i++) {
        data[i] = rand() % 2;
    }
    return data;
}

vector<int> divideRemainder(const vector<int>& bits, const vector<int>& poly) {
    int r = (int)poly.size() - 1;
    vector<int> buf = bits;
    for (int i = 0; i + (int)poly.size() <= (int)buf.size(); i++) {
        if (buf[i] == 1) {
            for (int j = 0; j < (int)poly.size(); j++) {
                buf[i + j] = buf[i + j] ^ poly[j];
            }
        }
    }
    vector<int> remainder(buf.end() - r, buf.end());
    return remainder;
}

vector<int> computeCRC(const vector<int>& data) {
    vector<int> extended = data;
    extended.insert(extended.end(), crcLength(), 0);
    return divideRemainder(extended, POLYNOMIAL);
}

bool packetHasError(const vector<int>& received) {
    vector<int> rem = divideRemainder(received, POLYNOMIAL);
    for (int i = 0; i < (int)rem.size(); i++) {
        if (rem[i] == 1) return true;
    }
    return false;
}

vector<int> joinBits(const vector<int>& a, const vector<int>& b) {
    vector<int> out = a;
    out.insert(out.end(), b.begin(), b.end());
    return out;
}

void printBits(const char* name, const vector<int>& bits) {
    cout << name << ": ";
    for (int i = 0; i < (int)bits.size(); i++) cout << bits[i];
    cout << endl;
}

vector<int> runStage(int dataLength) {
    cout << "\n=== Пакет из " << dataLength << " бит ===" << endl;
    vector<int> data = makePacket(dataLength);
    vector<int> crc = computeCRC(data);
    vector<int> packet = joinBits(data, crc);

    printBits("Данные", data);
    printBits("CRC", crc);
    printBits("Пакет (данные+CRC)", packet);

    printBits("Остаток при чистой передаче", divideRemainder(packet, POLYNOMIAL));
    cout << "Вердикт: " << (packetHasError(packet) ? "ОШИБКА" : "ошибок нет") << endl;

    vector<int> corrupted = packet;
    corrupted[0] = corrupted[0] ^ 1;
    printBits("Остаток при искажении бита 0", divideRemainder(corrupted, POLYNOMIAL));
    cout << "Вердикт: " << (packetHasError(corrupted) ? "ошибка обнаружена"
                                                      : "ошибка НЕ обнаружена") << endl;
    return packet;
}

int main() {
    srand(24);

    cout << "Полином G (вариант 24): ";
    for (int i = 0; i < (int)POLYNOMIAL.size(); i++) cout << POLYNOMIAL[i];
    cout << "  (степень 7, длина CRC = " << crcLength() << " бит)" << endl;

    runStage(20 + 24);
    vector<int> packet250 = runStage(250);

    int detected = 0;
    int missed = 0;
    for (int k = 0; k < (int)packet250.size(); k++) {
        vector<int> corrupted = packet250;
        corrupted[k] = corrupted[k] ^ 1;
        if (packetHasError(corrupted)) detected++;
        else missed++;
    }

    cout << "\n=== Эксперимент: одиночные искажения (п.5) ===" << endl;
    cout << "Всего итераций:      " << packet250.size() << endl;
    cout << "Обнаружено ошибок:   " << detected << endl;
    cout << "Пропущено ошибок:    " << missed << endl;

    return 0;
}