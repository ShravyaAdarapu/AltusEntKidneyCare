<?php
// Place this file OUTSIDE public_html at ../altus-private/config.php.
return [
    'dsn' => 'mysql:host=localhost;dbname=YOUR_DATABASE;charset=utf8mb4',
    'user' => 'YOUR_DATABASE_USER',
    'password' => 'YOUR_DATABASE_PASSWORD',
    'secret' => '', // Generate with: php -r "echo bin2hex(random_bytes(32));"
    'admin_user' => 'reception',
    'admin_hash' => '', // Generate with backend/bin/password.php.
    'require_https' => true,
    // Mailbox that sends confirmation emails to patients. Leave host empty to send none.
    // UPI account for the payment QR in booking emails. Leave id empty to send no QR.
    'upi' => ['id' => '', 'name' => ''],
    'mail' => [
        'host' => '', // smtp.hostinger.com for a Hostinger mailbox, smtp.gmail.com for Gmail.
        'port' => 465,
        'username' => '', // Full email address of the mailbox.
        'password' => '', // Mailbox password. Gmail needs an app password.
        'from' => '', // Same address as username.
        'reply_to' => 'altusentkidneycare@gmail.com', // Where patients' replies go.
        'clinic' => 'altusentkidneycare@gmail.com', // Told about each website booking and query. Leave empty for none.
    ],
];
