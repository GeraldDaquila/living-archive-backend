<?php
/**
 * Real disposable WordPress REST integration for standalone EI.
 * Run with: wp eval-file wp-content/test_ei_wordpress_rest_integration.php
 */
function ei_wp_assert($condition, $message) {
    if (!$condition) {
        fwrite(STDERR, "FAIL: " . $message . "\n");
        exit(1);
    }
    echo "PASS: " . $message . "\n";
}

$server = rest_get_server();
$routes = $server->get_routes();
$resolve_route = '/living-archive/emergency/v1/resolve';
$status_route = '/living-archive/emergency/v1/status';

ei_wp_assert(isset($routes[$resolve_route]), 'standalone EI resolve route registers in real WordPress REST bootstrap');
ei_wp_assert(isset($routes[$status_route]), 'standalone EI status route registers in real WordPress REST bootstrap');
ei_wp_assert(!class_exists('Living_Archive_Human_Relational_Navigator'), 'EI integration test does not load or depend on HRN');

$request = new WP_REST_Request('POST', $resolve_route);
$request->set_param('service_need', 'general_emergency');
$request->set_param('safety_state', 'acute');
$request->set_param('location', ['explicit_country' => 'PH']);
$response = rest_do_request($request);
ei_wp_assert(!is_wp_error($response), 'valid EI resource request does not return a WordPress error');
ei_wp_assert($response->get_status() === 200, 'valid EI resource request returns HTTP 200');
$data = $response->get_data();
ei_wp_assert(($data['engine_version'] ?? '') === '0.1.3', 'REST response identifies the standalone EI engine version');
ei_wp_assert(($data['registry_version'] ?? '') === '2026.11.09.001', 'REST response identifies the local canonical registry version');
ei_wp_assert(($data['selection']['selection_status'] ?? '') === 'SELECTED', 'verified Philippines emergency resource is selected');
ei_wp_assert(($data['presentation']['actions'][0]['value'] ?? '') === '911', 'verified Philippines emergency resource produces its telephone action');

// Valid equivalence selection is exercised through real WordPress REST dispatch.
$gb = new WP_REST_Request('POST', $resolve_route);
$gb->set_param('service_need', 'general_emergency');
$gb->set_param('safety_state', 'acute');
$gb->set_param('location', ['explicit_country' => 'GB']);
$gb_response = rest_do_request($gb);
$gb_data = $gb_response->get_data();
ei_wp_assert($gb_response->get_status() === 200, 'valid GB equivalence request returns HTTP 200');
ei_wp_assert(($gb_data['selection']['selection_status'] ?? '') === 'MULTIPLE_EQUIVALENT', 'valid GB 999/112 group resolves as MULTIPLE_EQUIVALENT');
$gb_actions = $gb_data['presentation']['actions'] ?? [];
$gb_numbers = array_values(array_map(function($action) { return $action['value'] ?? ''; }, $gb_actions));
sort($gb_numbers);
ei_wp_assert($gb_numbers === ['112', '999'], 'REST presentation includes every validated GB equivalent destination');

// Mutate only the disposable test registry to prove malformed equivalence data cannot be called.
$ei_registry_original = file_get_contents(LAEI_REGISTRY_FILE);
$ei_registry_data = json_decode($ei_registry_original, true);
$historical_unverified_registry = $ei_registry_data;
foreach ($historical_unverified_registry['verification_records'] as &$record) {
    if (($record['verification_id'] ?? '') === 'VER-PH-911-2026') {
        $record['status'] = 'unverified';
        $record['source_urls'] = [];
    }
}
unset($record);
file_put_contents(LAEI_REGISTRY_FILE, json_encode($historical_unverified_registry, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
ei_wp_assert(is_array(LAEI_Registry::load(true)), 'REST runtime retains structurally valid historical non-verified record without source URLs');
$historical_ph = new WP_REST_Request('POST', $resolve_route);
$historical_ph->set_param('service_need', 'general_emergency');
$historical_ph->set_param('safety_state', 'acute');
$historical_ph->set_param('location', ['explicit_country' => 'PH']);
$historical_ph_response = rest_do_request($historical_ph);
$historical_ph_data = $historical_ph_response->get_data();
ei_wp_assert(($historical_ph_data['selection']['selection_status'] ?? '') === 'VERIFICATION_UNVERIFIED', 'historical non-verified record remains ineligible through REST selection');
ei_wp_assert(empty($historical_ph_data['presentation']['actions']), 'historical non-verified record exposes no callable REST action');

$malformed_row_registry = $ei_registry_data;
$malformed_row_registry['resources'][0] = null;
file_put_contents(LAEI_REGISTRY_FILE, json_encode($malformed_row_registry, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
ei_wp_assert(LAEI_Registry::load(true) === null, 'REST runtime rejects null resource collection row without a PHP type error');
$malformed_row_ph = new WP_REST_Request('POST', $resolve_route);
$malformed_row_ph->set_param('service_need', 'general_emergency');
$malformed_row_ph->set_param('safety_state', 'acute');
$malformed_row_ph->set_param('location', ['explicit_country' => 'PH']);
$malformed_row_response = rest_do_request($malformed_row_ph);
$malformed_row_data = $malformed_row_response->get_data();
ei_wp_assert(empty($malformed_row_data['presentation']['actions']), 'malformed collection row cannot expose callable REST actions');


$duplicate_destination_registry = $ei_registry_data;
foreach ($duplicate_destination_registry['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['number'] = '9 9 9';
}
unset($resource);
file_put_contents(LAEI_REGISTRY_FILE, json_encode($duplicate_destination_registry, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
ei_wp_assert(LAEI_Registry::load(true) === null, 'registry loader rejects duplicate normalized destinations in an equivalence group');

$malformed_gb = new WP_REST_Request('POST', $resolve_route);
$malformed_gb->set_param('service_need', 'general_emergency');
$malformed_gb->set_param('safety_state', 'acute');
$malformed_gb->set_param('location', ['explicit_country' => 'GB']);
$malformed_gb_response = rest_do_request($malformed_gb);
$malformed_gb_data = $malformed_gb_response->get_data();
ei_wp_assert($malformed_gb_response->get_status() === 200, 'malformed registry is handled safely at the REST boundary');
ei_wp_assert(($malformed_gb_data['selection']['selection_status'] ?? '') !== 'MULTIPLE_EQUIVALENT', 'malformed GB group cannot produce MULTIPLE_EQUIVALENT');
ei_wp_assert(empty($malformed_gb_data['presentation']['actions']), 'malformed GB group produces no callable REST actions');

// Missing a group member from its shared evidence mapping is also rejected at REST time.
$incomplete_mapping_registry = $ei_registry_data;
foreach ($incomplete_mapping_registry['verification_records'] as &$record) {
    if (($record['verification_id'] ?? '') === 'VER-GB-999-112-2026') {
        $record['resource_ids'] = ['GB-999-EMERGENCY'];
    }
}
unset($record);
file_put_contents(LAEI_REGISTRY_FILE, json_encode($incomplete_mapping_registry, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
ei_wp_assert(LAEI_Registry::load(true) === null, 'registry loader rejects incomplete shared evidence mapping');

$incomplete_gb = new WP_REST_Request('POST', $resolve_route);
$incomplete_gb->set_param('service_need', 'general_emergency');
$incomplete_gb->set_param('safety_state', 'acute');
$incomplete_gb->set_param('location', ['explicit_country' => 'GB']);
$incomplete_gb_response = rest_do_request($incomplete_gb);
$incomplete_gb_data = $incomplete_gb_response->get_data();
ei_wp_assert(($incomplete_gb_data['selection']['selection_status'] ?? '') !== 'MULTIPLE_EQUIVALENT', 'incomplete evidence group cannot resolve as equivalent through REST');
ei_wp_assert(empty($incomplete_gb_data['presentation']['actions']), 'incomplete evidence group produces no callable REST actions');

// Alphabetic telephone content is not a removable presentation separator.
$alphabetic_registry = $ei_registry_data;
foreach ($alphabetic_registry['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['number'] = '9x99';
}
unset($resource);
file_put_contents(LAEI_REGISTRY_FILE, json_encode($alphabetic_registry, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
ei_wp_assert(LAEI_Registry::load(true) === null, 'registry loader rejects alphabetic telephone destination content');

$alphabetic_gb = new WP_REST_Request('POST', $resolve_route);
$alphabetic_gb->set_param('service_need', 'general_emergency');
$alphabetic_gb->set_param('safety_state', 'acute');
$alphabetic_gb->set_param('location', ['explicit_country' => 'GB']);
$alphabetic_response = rest_do_request($alphabetic_gb);
$alphabetic_data = $alphabetic_response->get_data();
ei_wp_assert(($alphabetic_data['selection']['selection_status'] ?? '') !== 'MULTIPLE_EQUIVALENT', 'alphabetic telephone content cannot resolve as equivalent through REST');
ei_wp_assert(empty($alphabetic_data['presentation']['actions']), 'alphabetic telephone content produces no callable REST actions');

// A group label without an explicit equivalent relationship is invalid at REST time.
$relationship_registry = $ei_registry_data;
foreach ($relationship_registry['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['resource_relationship'] = 'alternative';
}
unset($resource);
file_put_contents(LAEI_REGISTRY_FILE, json_encode($relationship_registry, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
ei_wp_assert(LAEI_Registry::load(true) === null, 'registry loader rejects implicit equivalence based on group label alone');

$relationship_gb = new WP_REST_Request('POST', $resolve_route);
$relationship_gb->set_param('service_need', 'general_emergency');
$relationship_gb->set_param('safety_state', 'acute');
$relationship_gb->set_param('location', ['explicit_country' => 'GB']);
$relationship_response = rest_do_request($relationship_gb);
$relationship_data = $relationship_response->get_data();
ei_wp_assert(($relationship_data['selection']['selection_status'] ?? '') !== 'MULTIPLE_EQUIVALENT', 'implicit equivalence cannot resolve through REST');
ei_wp_assert(empty($relationship_data['presentation']['actions']), 'implicit equivalence produces no callable REST actions');

// A scalar service_types value must fail closed without a PHP type error.
$service_type_registry = $ei_registry_data;
foreach ($service_type_registry['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['service_types'] = 'general_emergency';
}
unset($resource);
file_put_contents(LAEI_REGISTRY_FILE, json_encode($service_type_registry, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
ei_wp_assert(LAEI_Registry::load(true) === null, 'registry loader rejects scalar service type collections safely');

$service_type_gb = new WP_REST_Request('POST', $resolve_route);
$service_type_gb->set_param('service_need', 'general_emergency');
$service_type_gb->set_param('safety_state', 'acute');
$service_type_gb->set_param('location', ['explicit_country' => 'GB']);
$service_type_response = rest_do_request($service_type_gb);
$service_type_data = $service_type_response->get_data();
ei_wp_assert(($service_type_data['selection']['selection_status'] ?? '') !== 'MULTIPLE_EQUIVALENT', 'malformed service type collection cannot resolve as equivalent through REST');
ei_wp_assert(empty($service_type_data['presentation']['actions']), 'malformed service type collection produces no callable REST actions');

// Complete the remaining equivalence mutation acceptance cases through REST dispatch.
function ei_wp_assert_equivalence_rest_closed($registry_data, $case_name, $registry_must_reject = true) {
    file_put_contents(LAEI_REGISTRY_FILE, json_encode($registry_data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
    $loaded = LAEI_Registry::load(true);
    if ($registry_must_reject) {
        ei_wp_assert($loaded === null, $case_name . ': registry validator rejects malformed group');
    } else {
        ei_wp_assert(is_array($loaded), $case_name . ': structurally valid but ineligible group remains represented');
    }
    $request = new WP_REST_Request('POST', '/living-archive/emergency/v1/resolve');
    $request->set_param('service_need', 'general_emergency');
    $request->set_param('safety_state', 'acute');
    $request->set_param('location', ['explicit_country' => 'GB']);
    $response = rest_do_request($request);
    $data = $response->get_data();
    ei_wp_assert(($data['selection']['selection_status'] ?? '') !== 'MULTIPLE_EQUIVALENT', $case_name . ': malformed or ineligible group is not selected as equivalent');
    ei_wp_assert(empty($data['presentation']['actions']), $case_name . ': malformed or ineligible group exposes no callable REST actions');
}

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['verification_id'] = 'VER-PH-911-2026';
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'mixed verification IDs');

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['country_id'] = 'PH';
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'cross-country membership');

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['service_types'] = ['traffic'];
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'no common service');

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') {
        $resource['coverage'] = 'regional';
        $resource['region_id'] = 'LND';
    }
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'incompatible coverage');

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (in_array(($resource['resource_id'] ?? ''), ['GB-999-EMERGENCY', 'GB-112-EMERGENCY'], true)) {
        $resource['coverage'] = 'regional';
        $resource['region_id'] = ($resource['resource_id'] === 'GB-999-EMERGENCY') ? 'LND' : 'MAN';
    }
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'incompatible regional identifiers');

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['resource_id'] = 'GB-999-EMERGENCY';
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'duplicate resource ID');

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['access_method'] = 'web';
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'unsupported destination method');

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['status'] = 'retired';
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'retired group member');

$mutation = $ei_registry_data;
foreach ($mutation['resources'] as &$resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') $resource['equivalence_group'] = null;
}
unset($resource);
ei_wp_assert_equivalence_rest_closed($mutation, 'orphaned group membership');

$mutation = $ei_registry_data;
$third = null;
foreach ($mutation['resources'] as $resource) {
    if (($resource['resource_id'] ?? '') === 'GB-112-EMERGENCY') {
        $third = $resource;
        break;
    }
}
$third['resource_id'] = 'GB-123-EMERGENCY';
$third['number'] = '9-99';
$mutation['resources'][] = $third;
foreach ($mutation['verification_records'] as &$record) {
    if (($record['verification_id'] ?? '') === 'VER-GB-999-112-2026') $record['resource_ids'][] = 'GB-123-EMERGENCY';
}
unset($record);
ei_wp_assert_equivalence_rest_closed($mutation, 'third member duplicate normalized destination');

$mutation = $ei_registry_data;
foreach ($mutation['verification_records'] as &$record) {
    if (($record['verification_id'] ?? '') === 'VER-GB-999-112-2026') $record['resource_ids'][] = 'PH-911-GENERAL';
}
unset($record);
ei_wp_assert_equivalence_rest_closed($mutation, 'unrelated resource in shared evidence mapping');

$mutation = $ei_registry_data;
foreach ($mutation['verification_records'] as &$record) {
    if (($record['verification_id'] ?? '') === 'VER-GB-999-112-2026') $record['review_due'] = '2026-10-01';
}
unset($record);
ei_wp_assert_equivalence_rest_closed($mutation, 'expired shared evidence', false);

$mutation = $ei_registry_data;
foreach ($mutation['verification_records'] as &$record) {
    if (($record['verification_id'] ?? '') === 'VER-GB-999-112-2026') $record['verified_at'] = '2027-01-01';
}
unset($record);
ei_wp_assert_equivalence_rest_closed($mutation, 'future-dated shared evidence', false);

$mutation = $ei_registry_data;
foreach ($mutation['verification_records'] as &$record) {
    if (($record['verification_id'] ?? '') === 'VER-GB-999-112-2026') $record['status'] = 'unverified';
}
unset($record);
ei_wp_assert_equivalence_rest_closed($mutation, 'unverified shared evidence', false);

$mutation = $ei_registry_data;
foreach ($mutation['verification_records'] as &$record) {
    if (($record['verification_id'] ?? '') === 'VER-GB-999-112-2026') $record['source_urls'] = [];
}
unset($record);
ei_wp_assert_equivalence_rest_closed($mutation, 'provenance-incomplete shared evidence');

// Restore the disposable registry before the remaining positive controls.
file_put_contents(LAEI_REGISTRY_FILE, $ei_registry_original);
ei_wp_assert(is_array(LAEI_Registry::load(true)), 'canonical disposable registry is restored after malformed-group REST test');

$unknown = new WP_REST_Request('POST', $resolve_route);
$unknown->set_param('service_need', 'general_emergency');
$unknown->set_param('safety_state', 'acute');
$unknown->set_param('location', []);
$unknown_response = rest_do_request($unknown);
$unknown_data = $unknown_response->get_data();
ei_wp_assert(($unknown_data['selection']['selection_status'] ?? '') === 'LOCATION_REQUIRED', 'unknown location requests location confirmation');
ei_wp_assert(empty($unknown_data['presentation']['actions']), 'unknown location produces no callable telephone action');

$refused = new WP_REST_Request('POST', $resolve_route);
$refused->set_param('service_need', 'general_emergency');
$refused->set_param('safety_state', 'acute');
$refused->set_param('location', ['explicit_country' => 'PH', 'refused' => true]);
$refused_response = rest_do_request($refused);
$refused_data = $refused_response->get_data();
ei_wp_assert(($refused_data['selection']['selection_status'] ?? '') === 'LOCATION_REFUSED', 'refused location remains an explicit refusal state');
ei_wp_assert(empty($refused_data['presentation']['actions']), 'refused location produces no callable telephone action');

$unsupported = new WP_REST_Request('POST', $resolve_route);
$unsupported->set_param('service_need', 'general_emergency');
$unsupported->set_param('safety_state', 'acute');
$unsupported->set_param('location', ['explicit_country' => 'Japan']);
$unsupported_response = rest_do_request($unsupported);
$unsupported_data = $unsupported_response->get_data();
ei_wp_assert(($unsupported_data['selection']['selection_status'] ?? '') === 'UNSUPPORTED_COUNTRY', 'unsupported explicit country is distinguished from unknown location');
ei_wp_assert(empty($unsupported_data['presentation']['actions']), 'unsupported country produces no callable telephone action');

$get_resolve = new WP_REST_Request('GET', $resolve_route);
$get_response = rest_do_request($get_resolve);
ei_wp_assert($get_response->get_status() >= 400, 'resource resolution route rejects GET requests');

$status_response = rest_do_request(new WP_REST_Request('GET', $status_route));
ei_wp_assert($status_response->get_status() === 200, 'read-only EI status route responds successfully');

$visitor_content = new WP_REST_Request('POST', $resolve_route);
$visitor_content->set_param('service_need', 'general_emergency');
$visitor_content->set_param('location', ['explicit_country' => 'PH']);
$visitor_content->set_param('message', 'This visitor answer must not enter EI.');
$visitor_content_response = rest_do_request($visitor_content);
ei_wp_assert($visitor_content_response->get_status() === 400, 'EI rejects visitor message content at the REST boundary');

$extra_location = new WP_REST_Request('POST', $resolve_route);
$extra_location->set_param('service_need', 'general_emergency');
$extra_location->set_param('location', ['explicit_country' => 'PH', 'visitor_history' => 'not accepted']);
$extra_location_response = rest_do_request($extra_location);
ei_wp_assert($extra_location_response->get_status() === 400, 'EI rejects transcript-like fields inside location context');

$oversized_location = new WP_REST_Request('POST', $resolve_route);
$oversized_location->set_param('service_need', 'general_emergency');
$oversized_location->set_param('location', ['explicit_country' => str_repeat('P', 81)]);
$oversized_location_response = rest_do_request($oversized_location);
ei_wp_assert($oversized_location_response->get_status() === 400, 'EI rejects overlength location values');

$invalid_service = new WP_REST_Request('POST', $resolve_route);
$invalid_service->set_param('service_need', 'not_a_real_service');
$invalid_service->set_param('location', ['explicit_country' => 'PH']);
$invalid_service_response = rest_do_request($invalid_service);
ei_wp_assert($invalid_service_response->get_status() === 400, 'EI rejects unsupported service categories');

$update_result = get_option(LAEI_Update_Manager::OPTION_LAST_RESULT, []);
ei_wp_assert(($update_result['status'] ?? '') === 'disabled_security_gate', 'real WordPress runtime records remote updates as disabled fail-closed');
echo "All standalone EI WordPress REST integration tests passed.\n";
