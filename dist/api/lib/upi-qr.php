<?php
declare(strict_types=1);

require_once __DIR__ . '/QRCode/QRCode.php';

// UPI payment link with the exact fee. The appointment reference travels as the payment note.
function upiLink(array $upi, int $amount, string $reference): string {
    return 'upi://pay?pa=' . str_replace('%40', '@', rawurlencode($upi['id'])) . '&pn=' . rawurlencode($upi['name'])
        . '&am=' . $amount . '.00&cu=INR&tn=' . rawurlencode($reference);
}

final class UpiQr extends splitbrain\phpQRCode\QRCode {
    // Email apps do not show SVG, so the code is written as a black and white PNG.
    public static function png(string $data, int $scale = 8): string {
        $rows = (new self($data, ['s' => 'qrm']))->matrix();
        $margin = 4;
        $size = (count($rows) + 2 * $margin) * $scale;
        $raw = '';
        for ($y = -$margin; $y < count($rows) + $margin; $y++) {
            $bits = '';
            for ($x = -$margin; $x < count($rows) + $margin; $x++) $bits .= str_repeat(empty($rows[$y][$x]) ? '1' : '0', $scale);
            $line = "\0";
            foreach (str_split($bits, 8) as $byte) $line .= chr(bindec(str_pad($byte, 8, '1')));
            $raw .= str_repeat($line, $scale);
        }
        $chunk = static fn(string $type, string $body): string => pack('N', strlen($body)) . $type . $body . pack('N', crc32($type . $body));
        return "\x89PNG\r\n\x1a\n" . $chunk('IHDR', pack('NNCCCCC', $size, $size, 1, 0, 0, 0, 0)) . $chunk('IDAT', gzcompress($raw)) . $chunk('IEND', '');
    }

    private function matrix(): array {
        return $this->dispatch_encode($this->data, $this->options)['b'];
    }
}
