<?php
/**
 * Isolated EI registry provenance and expiry contract tests.
 * No WordPress installation, production database, or network calls required.
 */
define('ABSPATH', __DIR__ . '/');
$source_registry = __DIR__ . '/../../plugins/living-archive-emergency-intelligence/data/emergency-registry.json';
$temp_registry = tempnam(sys_get_temp_dir(), 'laei-registry-');
if ($temp_registry === false) throw new RuntimeException('Could not create temporary registry fixture.');
$registry_json = file_get_contents($source_registry);
if ($registry_json === false) throw new RuntimeException('Could not read canonical registry fixture.');
file_put_contents($temp_registry, $registry_json);
define('LAEI_REGISTRY_FILE', $temp_registry);

$GLOBALS['laei_test_now'] = strtotime('2026-11-09 12:00:00 UTC');
function current_time($type, $gmt = false) { return $GLOBALS['laei_test_now']; }
function sanitize_key($value) { return preg_replace('/[^a-z0-9_-]/', '', strtolower((string)$value)); }
function sanitize_text_field($value) { return trim(strip_tags((string)$value)); }

require_once __DIR__ . '/../../plugins/living-archive-emergency-intelligence/includes/class-lai-ei-registry.php';
require_once __DIR__ . '/../../plugins/living-archive-emergency-intelligence/includes/class-lai-ei-resource-selector.php';
require_once __DIR__ . '/../../plugins/living-archive-emergency-intelligence/includes/class-lai-ei-presenter.php';

function ei_assert($condition, $message) {
    if (!$condition) { fwrite(STDERR, "FAIL: " . $message . "\n"); exit(1); }
    echo "PASS: " . $message . "\n";
}
function ei_load_fixture($data) {
    file_put_contents(LAEI_REGISTRY_FILE, json_encode($data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
    return LAEI_Registry::load(true);
}
function ei_location($country) {
    return [
        'resolution_status' => 'RESOLVED',
        'resource_selection_confidence' => 'high',
        'location' => [
            'country' => ['value' => $country],
            'region' => ['value' => 'NCR'],
        ],
    ];
}
function ei_actions($selection) {
    $presentation = LAEI_Presenter::present($selection, 'acute_emergency');
    return $presentation['actions'] ?? [];
}

$canonical = json_decode($registry_json, true);
ei_assert(is_array($canonical), 'canonical registry fixture parses as JSON');
ei_assert(($canonical['schema_version'] ?? '') === '0.2', 'registry uses the provenance-aware schema version');
ei_assert(LAEI_Registry::validate_candidate($canonical)['valid'] === true, 'complete canonical registry passes candidate validation');
ei_load_fixture($canonical);

$selected = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(($selected['selection_status'] ?? '') === 'SELECTED', 'current verified Philippines emergency resource is selected');
$selected_actions = ei_actions($selected);
ei_assert(count($selected_actions) === 1 && ($selected_actions[0]['value'] ?? '') === '911', 'current verified resource produces exactly its callable telephone action');

$expired = $canonical;
foreach ($expired['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') $record['review_due'] = '2026-11-08';
}
unset($record);
ei_load_fixture($expired);
$expired_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(($expired_selection['selection_status'] ?? '') === 'VERIFICATION_EXPIRED', 'expired verification is explicitly rejected');
ei_assert(count(ei_actions($expired_selection)) === 0, 'expired resource cannot generate a telephone action');

$future = $canonical;
foreach ($future['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') $record['verified_at'] = '2026-11-10';
}
unset($record);
ei_load_fixture($future);
$future_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(($future_selection['selection_status'] ?? '') === 'VERIFICATION_FUTURE_DATED', 'future-dated verification is explicitly rejected');
ei_assert(count(ei_actions($future_selection)) === 0, 'future-dated verification cannot generate a telephone action');

$unverified = $canonical;
foreach ($unverified['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') $record['status'] = 'unverified';
}
unset($record);
ei_load_fixture($unverified);
$unverified_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(($unverified_selection['selection_status'] ?? '') === 'VERIFICATION_UNVERIFIED', 'unverified resource is explicitly rejected');
ei_assert(count(ei_actions($unverified_selection)) === 0, 'unverified resource cannot generate a telephone action');

// Structurally valid historical non-verified records may retain an empty source list,
// but they must remain non-callable and must not be upgraded by structural acceptance.
$historical_unverified = $canonical;
foreach ($historical_unverified['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') {
        $record['status'] = 'unverified';
        $record['source_urls'] = [];
    }
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($historical_unverified)['valid'] === true, 'non-verified historical record with empty source URLs remains structurally valid');
ei_load_fixture($historical_unverified);
$historical_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(($historical_selection['selection_status'] ?? '') === 'VERIFICATION_UNVERIFIED', 'structurally retained historical record remains non-callable');
ei_assert(count(ei_actions($historical_selection)) === 0, 'empty-source historical record cannot generate a callable action');

$malformed_rows = [];
$mutation = $canonical;
$mutation['countries'][0] = null;
$malformed_rows['null country row'] = $mutation;
$mutation = $canonical;
$mutation['architectures'][0] = 'not-an-object';
$malformed_rows['scalar architecture row'] = $mutation;
$mutation = $canonical;
$mutation['resources'][0] = null;
$malformed_rows['null resource row'] = $mutation;
$mutation = $canonical;
$mutation['verification_records'][0] = false;
$malformed_rows['scalar verification row'] = $mutation;
$mutation = $canonical;
$mutation['countries'][0]['aliases'] = 'not-an-array';
$malformed_rows['scalar country aliases'] = $mutation;
$mutation = $canonical;
$mutation['architectures'][0]['services'] = ['medical', []];
$malformed_rows['malformed architecture service member'] = $mutation;
$mutation = $canonical;
$mutation['resources'][0]['service_types'] = 'general_emergency';
$malformed_rows['scalar resource service collection'] = $mutation;
$mutation = $canonical;
$mutation['verification_records'][0]['resource_ids'] = 'PH-911-GENERAL';
$malformed_rows['scalar verification resource mapping'] = $mutation;
foreach ($malformed_rows as $mutation_name => $mutation_data) {
    ei_assert(LAEI_Registry::validate_candidate($mutation_data)['valid'] === false, 'structural mutation rejected: ' . $mutation_name);
}

$no_sources = $canonical;
foreach ($no_sources['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') $record['source_urls'] = [];
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($no_sources)['valid'] === false, 'candidate validator rejects a verification record without source URLs');
$no_sources_loaded = ei_load_fixture($no_sources);
ei_assert($no_sources_loaded === null, 'runtime loader rejects a local registry with missing source provenance');
$no_sources_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(count(ei_actions($no_sources_selection)) === 0, 'a local registry with missing source provenance cannot generate a telephone action');

$bad_url = $canonical;
foreach ($bad_url['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') $record['source_urls'] = ['http://not-secure.example/source'];
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($bad_url)['valid'] === false, 'candidate validator rejects non-HTTPS source URLs');

$wrong_mapping = $canonical;
foreach ($wrong_mapping['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') $record['resource_ids'] = ['US-911-GENERAL'];
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($wrong_mapping)['valid'] === false, 'candidate validator rejects verification records mapped to the wrong resource');
$wrong_mapping_loaded = ei_load_fixture($wrong_mapping);
ei_assert($wrong_mapping_loaded === null, 'runtime loader rejects a local registry with mismatched resource-to-evidence mapping');
$wrong_mapping_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(count(ei_actions($wrong_mapping_selection)) === 0, 'a local registry with mismatched evidence mapping cannot generate a telephone action');

$missing_authority = $canonical;
foreach ($missing_authority['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') unset($record['authority_level']);
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($missing_authority)['valid'] === false, 'candidate validator rejects missing authority metadata');
$missing_authority_loaded = ei_load_fixture($missing_authority);
ei_assert($missing_authority_loaded === null, 'runtime loader rejects a local registry with incomplete authority metadata');
$missing_authority_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(count(ei_actions($missing_authority_selection)) === 0, 'a local registry with incomplete authority metadata cannot generate a telephone action');

$missing_verification = $canonical;
foreach ($missing_verification['resources'] as &$resource) {
    if ($resource['resource_id'] === 'PH-911-GENERAL') $resource['verification_id'] = 'VER-NOT-PRESENT';
}
unset($resource);
$missing_verification_loaded = ei_load_fixture($missing_verification);
ei_assert($missing_verification_loaded === null, 'runtime loader rejects a local registry referencing a missing verification record');
$missing_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(count(ei_actions($missing_selection)) === 0, 'a local registry referencing a missing verification record cannot generate a telephone action');

$invalid_date = $canonical;
foreach ($invalid_date['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-PH-911-2026') $record['review_due'] = '2026-02-31';
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($invalid_date)['valid'] === false, 'candidate validator rejects impossible calendar dates');
$invalid_date_loaded = ei_load_fixture($invalid_date);
ei_assert($invalid_date_loaded === null, 'runtime loader rejects a local registry containing an impossible calendar date');
$invalid_date_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
ei_assert(count(ei_actions($invalid_date_selection)) === 0, 'a local registry with an impossible verification date cannot generate a telephone action');

ei_load_fixture($canonical);
$with_alternative = $canonical;
$with_alternative['resources'][] = [
    'resource_id' => 'PH-911-ALTERNATIVE',
    'country_id' => 'PH',
    'region_id' => null,
    'service_types' => ['general_emergency'],
    'display_name' => 'Test Alternative Emergency Dispatch',
    'number' => '1122',
    'access_method' => 'telephone',
    'coverage' => 'national',
    'availability' => '24_7',
    'resource_relationship' => 'secondary',
    'equivalence_group' => null,
    'routing_model' => 'central_dispatch',
    'verification_id' => 'VER-PH-ALT-2026',
    'presentation_priority' => 50,
    'status' => 'active',
];
$with_alternative['verification_records'][] = [
    'verification_id' => 'VER-PH-ALT-2026',
    'status' => 'verified',
    'authority_level' => 'national_government',
    'verification_scope' => 'national',
    'verified_at' => '2026-09-29',
    'review_due' => '2027-03-29',
    'source' => 'Disposable test fixture',
    'evidence_type' => 'official_government_publication',
    'resource_ids' => ['PH-911-ALTERNATIVE'],
    'source_urls' => ['https://example.gov/emergency'],
];
ei_assert(LAEI_Registry::validate_candidate($with_alternative)['valid'] === true, 'secondary-resource test fixture has complete provenance');
ei_load_fixture($with_alternative);
$alternative_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('PH'), 'acute');
$alternative_presentation = LAEI_Presenter::present($alternative_selection, 'acute_emergency');
ei_assert(($alternative_presentation['actions'][0]['value'] ?? '') === '911', 'verified primary emergency resource remains the primary action');
ei_assert(($alternative_presentation['secondary'][0]['phone'] ?? '') === '1122', 'verified secondary emergency resource is presented as an alternative action');

ei_load_fixture($canonical);
$equivalent = LAEI_Resource_Selector::select('general_emergency', ei_location('GB'), 'acute');
ei_assert(($equivalent['selection_status'] ?? '') === 'MULTIPLE_EQUIVALENT', 'UK 999/112 equivalence remains available with shared explicit provenance');
$equivalent_actions = ei_actions($equivalent);
$equivalent_numbers = array_values(array_map(function($action) { return $action['value'] ?? ''; }, $equivalent_actions));
sort($equivalent_numbers);
ei_assert($equivalent_numbers === ['112','999'], 'both equivalent UK numbers are callable only while their shared verification remains current');


// A validated group larger than two members must survive selection and presentation intact.
$three_member_group = $canonical;
$third_equivalent = $three_member_group['resources'][7];
$third_equivalent['resource_id'] = 'GB-123-EMERGENCY';
$third_equivalent['number'] = '123';
$third_equivalent['display_name'] = 'Emergency Services';
$third_equivalent['verification_id'] = 'VER-GB-999-112-2026';
$third_equivalent['equivalence_group'] = 'GB-EMERGENCY';
$third_equivalent['resource_relationship'] = 'equivalent';
$third_equivalent['status'] = 'active';
$third_equivalent['service_types'] = ['general_emergency', 'police', 'fire', 'medical', 'rescue'];
$third_equivalent['coverage'] = 'national';
$third_equivalent['region_id'] = null;
$third_member_id = $third_equivalent['resource_id'];
$three_member_group['resources'][] = $third_equivalent;
foreach ($three_member_group['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-GB-999-112-2026') $record['resource_ids'][] = $third_member_id;
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($three_member_group)['valid'] === true, 'three-member equivalence group with exact shared evidence is valid');
ei_load_fixture($three_member_group);
$three_member_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('GB'), 'acute');
ei_assert(($three_member_selection['selection_status'] ?? '') === 'MULTIPLE_EQUIVALENT', 'three-member equivalence group is selected as a complete group');
ei_assert(count($three_member_selection['primary'] ?? []) === 3, 'selector does not truncate a valid equivalence group to two resources');
$three_member_presentation = LAEI_Presenter::present($three_member_selection, 'acute_emergency');
ei_assert(count($three_member_presentation['actions'] ?? []) === 3, 'presenter preserves all three validated equivalence actions');

ei_load_fixture($canonical);

/* Equivalence-group mutation acceptance: malformed groups must fail closed. */
$equivalence_mutations = [];

// Missing a group member from the shared verification mapping.
$mutation = $canonical;
foreach ($mutation['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-GB-999-112-2026') $record['resource_ids'] = ['GB-999-EMERGENCY'];
}
unset($record);
$equivalence_mutations['incomplete shared verification mapping'] = $mutation;

// Shared verification mapping includes a resource outside the group.
$mutation = $canonical;
foreach ($mutation['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-GB-999-112-2026') $record['resource_ids'][] = 'PH-911-GENERAL';
}
unset($record);
$equivalence_mutations['extra resource in shared verification mapping'] = $mutation;

// Group members must remain in one country.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['country_id'] = 'PH';
}
unset($resource);
$equivalence_mutations['cross-country equivalence group'] = $mutation;

// Group members must share at least one service type.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['service_types'] = ['traffic'];
}
unset($resource);
$equivalence_mutations['no common service type'] = $mutation;

// Service type collections must be arrays of non-empty strings.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['service_types'] = 'general_emergency';
}
unset($resource);
$equivalence_mutations['scalar service type collection'] = $mutation;

// Service type arrays cannot contain non-string or empty values.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['service_types'] = ['general_emergency', []];
}
unset($resource);
$equivalence_mutations['malformed service type member'] = $mutation;

// Group members must have compatible coverage and region.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') {
        $resource['coverage'] = 'regional';
        $resource['region_id'] = 'LND';
    }
}
unset($resource);
$equivalence_mutations['incompatible coverage'] = $mutation;

// Regional members must share the same region identifier.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if (in_array($resource['resource_id'], ['GB-999-EMERGENCY', 'GB-112-EMERGENCY'], true)) {
        $resource['coverage'] = 'regional';
        $resource['region_id'] = $resource['resource_id'] === 'GB-999-EMERGENCY' ? 'LND' : 'MAN';
    }
}
unset($resource);
$equivalence_mutations['incompatible regional identifiers'] = $mutation;

// Normalized telephone destinations must be distinct.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['number'] = '9 9 9';
}
unset($resource);
$equivalence_mutations['duplicate normalized destination'] = $mutation;

// Alphabetic characters are not presentation separators and must not be silently stripped.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['number'] = '9x99';
}
unset($resource);
$equivalence_mutations['alphabetic telephone destination'] = $mutation;

// All group members must share the same verification record.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['verification_id'] = 'VER-PH-911-2026';
}
unset($resource);
$equivalence_mutations['mixed verification records'] = $mutation;

// A group cannot be reduced to one member by removing its group label.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['equivalence_group'] = null;
}
unset($resource);
$equivalence_mutations['singleton equivalence group'] = $mutation;

// Group members cannot have mixed lifecycle status.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['status'] = 'retired';
}
unset($resource);
$equivalence_mutations['mixed active and retired members'] = $mutation;

// Equivalent groups are telephone-only until another method has a defined normalizer.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['access_method'] = 'web';
}
unset($resource);
$equivalence_mutations['unsupported destination method'] = $mutation;

// A group label alone cannot establish an equivalent resource relationship.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['resource_relationship'] = 'alternative';
}
unset($resource);
$equivalence_mutations['implicit equivalence from group label only'] = $mutation;

// Resource IDs remain globally unique even when one duplicate appears in a group.
$mutation = $canonical;
foreach ($mutation['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['resource_id'] = 'GB-999-EMERGENCY';
}
unset($resource);
$equivalence_mutations['duplicate resource ID'] = $mutation;

foreach ($equivalence_mutations as $mutation_name => $mutation_data) {
    ei_assert(
        LAEI_Registry::validate_candidate($mutation_data)['valid'] === false,
        'equivalence mutation rejected: ' . $mutation_name
    );
}

// A valid group must not be partially selected when only one member supports the request.
$service_partial = $canonical;
foreach ($service_partial['resources'] as &$resource) {
    if ($resource['resource_id'] === 'GB-112-EMERGENCY') $resource['service_types'] = ['fire'];
}
unset($resource);
ei_assert(
    LAEI_Registry::validate_candidate($service_partial)['valid'] === true,
    'equivalence group with a shared service remains structurally valid'
);
ei_load_fixture($service_partial);
$partial_group_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('GB'), 'acute');
ei_assert(
    ($partial_group_selection['selection_status'] ?? '') !== 'SELECTED' &&
    ($partial_group_selection['selection_status'] ?? '') !== 'MULTIPLE_EQUIVALENT',
    'selector never exposes a partial equivalence group for a non-common service'
);
ei_assert(count(ei_actions($partial_group_selection)) === 0, 'partial equivalence group produces no callable action');
ei_assert(($partial_group_selection['selection_status'] ?? '') === 'EQUIVALENCE_GROUP_INVALID', 'partial equivalence group has an explicit invalid-group fallback status');

// A shared group whose evidence becomes unverified remains structurally preserved but non-callable.
$unverified_group = $canonical;
foreach ($unverified_group['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-GB-999-112-2026') $record['status'] = 'unverified';
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($unverified_group)['valid'] === true, 'unverified group remains structurally represented');
ei_load_fixture($unverified_group);
$unverified_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('GB'), 'acute');
ei_assert(count(ei_actions($unverified_selection)) === 0, 'unverified equivalence group produces no callable actions');
ei_assert(($unverified_selection['selection_status'] ?? '') === 'VERIFICATION_UNVERIFIED', 'unverified equivalence group exposes explicit verification fallback');

// Expired shared evidence cannot make any member of the group callable.
$expired_group = $canonical;
foreach ($expired_group['verification_records'] as &$record) {
    if ($record['verification_id'] === 'VER-GB-999-112-2026') $record['review_due'] = '2026-10-01';
}
unset($record);
ei_assert(LAEI_Registry::validate_candidate($expired_group)['valid'] === true, 'expired group evidence remains structurally represented');
ei_load_fixture($expired_group);
$expired_selection = LAEI_Resource_Selector::select('general_emergency', ei_location('GB'), 'acute');
ei_assert(count(ei_actions($expired_selection)) === 0, 'expired equivalence group produces no callable actions');
ei_assert(($expired_selection['selection_status'] ?? '') === 'VERIFICATION_EXPIRED', 'expired equivalence group exposes explicit verification fallback');

ei_load_fixture($canonical);
$malformed_presentation = LAEI_Presenter::present([
    'selection_status' => 'MULTIPLE_EQUIVALENT',
    'equivalence_group' => 'GB-EMERGENCY',
    'primary' => [$canonical['resources'][0]],
    'location' => ei_location('GB'),
], 'acute_emergency');
ei_assert(count($malformed_presentation['actions'] ?? []) === 0, 'presenter rejects a malformed one-member MULTIPLE_EQUIVALENT payload');

$malformed_relationship_presentation = LAEI_Presenter::present([
    'selection_status' => 'MULTIPLE_EQUIVALENT',
    'equivalence_group' => 'GB-EMERGENCY',
    'primary' => [
        $canonical['resources'][0],
        array_merge($canonical['resources'][1], ['resource_relationship' => 'alternative']),
    ],
    'location' => ei_location('GB'),
], 'acute_emergency');
ei_assert(count($malformed_relationship_presentation['actions'] ?? []) === 0, 'presenter rejects a group member without explicit equivalent relationship');

$duplicate_member_presentation = LAEI_Presenter::present([
    'selection_status' => 'MULTIPLE_EQUIVALENT',
    'equivalence_group' => 'GB-EMERGENCY',
    'primary' => [
        $canonical['resources'][0],
        array_merge($canonical['resources'][1], ['resource_id' => $canonical['resources'][0]['resource_id']]),
    ],
    'location' => ei_location('GB'),
], 'acute_emergency');
ei_assert(count($duplicate_member_presentation['actions'] ?? []) === 0, 'presenter rejects duplicate resource IDs in a purported equivalence group');

@unlink($temp_registry);
echo "All EI provenance and expiry contract tests passed.\n";
