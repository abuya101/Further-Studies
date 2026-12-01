<?php

// Locate the report created by Python.
$reportFile = __DIR__ . "/summary.json";

if (!is_file($reportFile)) {
    exit("Report not found. Run python3 main.py first.");
}

// Read the report as text.
$json = file_get_contents($reportFile);

if ($json === false) {
    exit("Could not read the report.");
}

try {
    // Convert JSON into an associative array.
    $summary = json_decode($json, true, 512, JSON_THROW_ON_ERROR);
} catch (JsonException $error) {
    exit("The report contains invalid JSON.");
}

// Retrieve the cleaned records from the latest import.
$calls = $summary["valid_calls"];

// Safely display values inside HTML.
function escape($value) {
    return htmlspecialchars(
        (string) $value,
        ENT_QUOTES | ENT_SUBSTITUTE,
        "UTF-8"
    );
}
?>

<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Cleaned Call Records</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <h1>Cleaned Call Records</h1>

    <p><a href="dashboard.php">Back to dashboard</a></p>

    <p>Valid records in the latest import: <?= count($calls) ?></p>

    <p>
        Report generated:
        <?= escape($summary["generated_at"]) ?>
    </p>

    <!-- Allow horizontal scrolling on smaller screens. -->
    <div style="overflow-x: auto;">
        <table>
            <thead>
                <tr>
                    <th scope="col">Call ID</th>
                    <th scope="col">Date</th>
                    <th scope="col">Customer</th>
                    <th scope="col">Phone</th>
                    <th scope="col">Status</th>
                    <th scope="col">Duration (seconds)</th>
                </tr>
            </thead>
            <tbody>
                <?php if (count($calls) === 0): ?>
                    <tr>
                        <td colspan="6">No cleaned records available.</td>
                    </tr>
                <?php endif; ?>

                <?php foreach ($calls as $call): ?>
                    <tr>
                        <td><?= escape($call["call_id"]) ?></td>
                        <td><?= escape($call["date"]) ?></td>
                        <td><?= escape($call["customer"]) ?></td>
                        <td><?= escape($call["phone"]) ?></td>
                        <td><?= escape($call["status"]) ?></td>
                        <td><?= escape($call["duration_seconds"]) ?></td>
                    </tr>
                <?php endforeach; ?>
            </tbody>
        </table>
    </div>
</body>
</html>