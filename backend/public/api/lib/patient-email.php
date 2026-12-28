<?php
declare(strict_types=1);

// Confirmation emails to patients, and notices of website requests to the clinic. Mail settings live in altus-private/config.php under 'mail'.
// Neither email repeats the patient's concern or message.

require_once __DIR__ . '/PHPMailer/Exception.php';
require_once __DIR__ . '/PHPMailer/PHPMailer.php';
require_once __DIR__ . '/PHPMailer/SMTP.php';

const CLINIC_NAME = 'Altus ENT & Kidney Care';
const CLINIC_PHONE = '99668 81811';
const CLINIC_ADDRESS = '3rd Floor, AV Complex, beside Aparna One, Dwaraka Nagar Colony, Shaikpet, Hyderabad 500104';
const CLINIC_SITE = 'https://altusentkidneycare.com';

function bookingDetails(array $booking): array {
    $time = dateValue($booking['date'])->setTime(intdiv($booking['minute'], 60), $booking['minute'] % 60);
    return [
        'Doctor' => $booking['doctor'],
        'Consultation' => $booking['mode'] === 'online' ? 'Online consultation (₹' . number_format(ONLINE_FEE) . ')' : 'In-clinic visit',
        'Date and time' => $time->format('l, j F Y') . ' at ' . $time->format('g:i A') . ' IST',
        'Reference' => $booking['reference'],
    ];
}

function appointmentEmail(array $booking): array {
    $online = $booking['mode'] === 'online';
    $time = dateValue($booking['date'])->setTime(intdiv($booking['minute'], 60), $booking['minute'] % 60);
    $details = bookingDetails($booking);
    if (!$online) $details['Address'] = CLINIC_ADDRESS;
    return [
        'subject' => 'Appointment request received: ' . $time->format('j M Y, g:i A'),
        'heading' => 'We have received your appointment request',
        'intro' => 'Thank you for choosing ' . CLINIC_NAME . '. Our front desk will contact you to confirm this appointment.',
        'details' => $details,
        'notes' => [
            $online
                ? 'Our front desk will call you to share the payment and joining details.'
                : 'Please bring your previous reports, scans and discharge summaries, the medicines you take, and a government photo ID.',
            'To change or cancel, call ' . CLINIC_PHONE . ' and mention your reference.',
        ],
    ];
}

function enquiryEmail(string $reference): array {
    return [
        'subject' => 'We have received your enquiry: ' . $reference,
        'heading' => 'We have received your enquiry',
        'intro' => 'Thank you for contacting ' . CLINIC_NAME . '. Our front desk will get in touch with you.',
        'details' => ['Reference' => $reference],
        'notes' => ['If you need an answer sooner, call ' . CLINIC_PHONE . '.'],
    ];
}

// Anyone can type a name into the form, so a name that carries a link or number is left out.
function greeting(string $name): string {
    $name = trim(preg_replace('/\s+/u', ' ', $name));
    return preg_match('~://|@|www\.|[a-z0-9-]{2,}\.[a-z]{2,}|\d{5,}~i', $name) ? 'Hello,' : 'Dear ' . $name . ',';
}

function emailText(string $greeting, array $content): string {
    $lines = [$greeting, '', $content['intro'], ''];
    foreach ($content['details'] as $label => $value) $lines[] = $label . ': ' . $value;
    array_push($lines, '', ...$content['notes']);
    if (empty($content['for_clinic'])) array_push($lines, '', 'In an emergency, call 108 or go to the nearest hospital.');
    array_push($lines, '', CLINIC_NAME, CLINIC_PHONE, CLINIC_SITE);
    return implode("\n", $lines);
}

function emailHtml(string $greeting, array $content): string {
    $e = static fn(string $value): string => htmlspecialchars($value, ENT_QUOTES, 'UTF-8');
    $rows = '';
    foreach ($content['details'] as $label => $value) {
        $rows .= '<tr><td style="padding:10px 16px;border-bottom:1px solid #e8ddcf"><span style="font-size:13px;color:#75655a">' . $e($label)
            . '</span><br><strong style="font-size:16px;color:#3b2418">' . $e($value) . '</strong></td></tr>';
    }
    $notes = '';
    foreach ($content['notes'] as $note) $notes .= '<p style="margin:0 0 12px">' . $e($note) . '</p>';
    return '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>'
        . '<body style="margin:0;padding:0;background:#f6f0e8"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f6f0e8"><tr><td align="center" style="padding:24px 12px">'
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border:1px solid #e8ddcf;border-radius:12px;font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.5;color:#3b2418">'
        . '<tr><td align="center" style="padding:28px 24px 8px"><img src="' . CLINIC_SITE . '/assets/img/altus-logo.png" width="110" alt="' . $e(CLINIC_NAME) . '" style="display:block;border:0;height:auto"></td></tr>'
        . '<tr><td style="padding:12px 24px 24px"><h1 style="margin:0 0 16px;font-size:22px;line-height:1.3;font-weight:bold;text-align:center">' . $e($content['heading']) . '</h1>'
        . '<p style="margin:0 0 12px">' . $e($greeting) . '</p><p style="margin:0 0 20px">' . $e($content['intro']) . '</p>'
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 20px;background:#fbf8f3;border:1px solid #e8ddcf;border-bottom:0">' . $rows . '</table>'
        . $notes . (empty($content['for_clinic']) ? '<p style="margin:0;font-size:14px;color:#75655a">In an emergency, call 108 or go to the nearest hospital.</p>' : '') . '</td></tr>'
        . '<tr><td align="center" style="padding:16px 24px;background:#4a2c1d;border-radius:0 0 11px 11px;font-size:14px;color:#ffffff">' . $e(CLINIC_NAME)
        . '<br><a href="tel:+919966881811" style="color:#ffffff">' . CLINIC_PHONE . '</a> · <a href="' . CLINIC_SITE . '" style="color:#ffffff">altusentkidneycare.com</a></td></tr>'
        . '</table></td></tr></table></body></html>';
}

// Notice to the clinic inbox. The concern or message stays at the clinic desk, because it can hold health details.
function clinicEmail(string $kind, string $name, string $phone, string $email, array $details): array {
    return [
        'subject' => 'New ' . $kind . ' from ' . $name,
        'heading' => 'New ' . $kind . ' from the website',
        'intro' => $kind === 'booking' ? 'Please contact the patient to confirm this appointment.' : 'Please contact the patient to answer this query.',
        'details' => ['Patient' => $name, 'Phone' => $phone, 'Email' => $email === '' ? 'Not given' : $email] + $details,
        'notes' => ['Sign in to the clinic desk to read what the patient wrote: ' . CLINIC_SITE . '/admin/reception'],
        'for_clinic' => true,
    ];
}

function sendPatientEmail(string $to, string $name, array $content): bool {
    // One address can receive only a few emails a day, whoever fills in the form.
    if ($to === '' || !mailConfigured() || countHit('patient-email|' . strtolower($to), 86400) > 6) return false;
    return deliverEmail($to, greeting($name), $content, $GLOBALS['config']['mail']['reply_to'] ?? '');
}

function sendClinicEmail(string $patientEmail, array $content): bool {
    $to = $GLOBALS['config']['mail']['clinic'] ?? '';
    // Replying to the notice writes to the patient.
    return $to !== '' && mailConfigured() && deliverEmail($to, 'Hello,', $content, $patientEmail);
}

function mailConfigured(): bool {
    return !empty($GLOBALS['config']['mail']['host']);
}

// Returns true once the mail server has accepted the email. A failure is logged and never
// undoes the saved appointment or enquiry. Both emails of a request share one connection.
function deliverEmail(string $to, string $greeting, array $content, string $replyTo): bool {
    static $mail = null, $unreachable = false;
    if ($unreachable) return false;
    try {
        if ($mail === null) {
            $settings = $GLOBALS['config']['mail'];
            $mail = new PHPMailer\PHPMailer\PHPMailer(true);
            $mail->isSMTP();
            $mail->Host = $settings['host'];
            $mail->Port = (int)($settings['port'] ?? 465);
            $mail->SMTPSecure = $settings['encryption'] ?? ($mail->Port === 587 ? 'tls' : 'ssl');
            $mail->SMTPAutoTLS = $mail->SMTPSecure !== '';
            $mail->SMTPAuth = ($settings['username'] ?? '') !== '';
            $mail->Username = $settings['username'] ?? '';
            $mail->Password = $settings['password'] ?? '';
            $mail->SMTPKeepAlive = true;
            // The patient is waiting for the page, so give up quickly on a slow mail server.
            $mail->Timeout = 8;
            $mail->getSMTPInstance()->Timelimit = 8;
            $mail->CharSet = 'UTF-8';
            $mail->XMailer = ' ';
            $mail->addCustomHeader('Auto-Submitted', 'auto-generated');
            $mail->setFrom($settings['from'] ?? $settings['username'], CLINIC_NAME);
            $mail->isHTML(true);
            $unreachable = true;
            $mail->smtpConnect();
            $unreachable = false;
        }
        $mail->clearAddresses();
        $mail->clearReplyTos();
        $mail->addAddress($to);
        if ($replyTo !== '') $mail->addReplyTo($replyTo);
        $mail->Subject = $content['subject'];
        $mail->Body = emailHtml($greeting, $content);
        $mail->AltBody = emailText($greeting, $content);
        return $mail->send();
    } catch (Throwable $error) {
        error_log('Altus email failed: ' . str_ireplace([$to, $replyTo === '' ? $to : $replyTo], '[address]', $error->getMessage()));
        return false;
    }
}
