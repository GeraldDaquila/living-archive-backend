<?php
if (!defined('ABSPATH')) exit;

class LAEI_Registry {
    private static $registry = null;

    public static function init() {
        self::load();
    }

    public static function load($force = false) {
        if (self::$registry !== null && !$force) return self::$registry;
        if ($force) self::$registry = null;
        if (!file_exists(LAEI_REGISTRY_FILE)) return null;
        $json = file_get_contents(LAEI_REGISTRY_FILE);
        $data = json_decode($json, true);
        if (!is_array($data)) return null;
        $validation = self::validate_candidate($data);
        if (empty($validation['valid'])) return null;
        self::$registry = $data;
        return self::$registry;
    }

    public static function get() { return self::load(); }

    public static function version() {
        $r = self::load();
        return $r['registry_version'] ?? null;
    }

    public static function resolve_country_id($country_input) {
        $value = strtoupper(trim((string)$country_input));
        if ($value === '') return '';
        $r = self::load();
        foreach (($r['countries'] ?? []) as $country) {
            $id = strtoupper((string)($country['country_id'] ?? ''));
            $iso = strtoupper((string)($country['iso2'] ?? ''));
            if ($value === $id || $value === $iso) return $id;
            foreach (($country['aliases'] ?? []) as $alias) {
                if ($value === strtoupper(trim((string)$alias))) return $id;
            }
            if ($value === strtoupper(trim((string)($country['name'] ?? '')))) return $id;
        }
        return '';
    }

    public static function get_country($country_id) {
        $resolved = self::resolve_country_id($country_id);
        if ($resolved === '') return null;
        $r = self::load();
        foreach (($r['countries'] ?? []) as $country) {
            if (($country['country_id'] ?? '') === $resolved) return $country;
        }
        return null;
    }

    public static function get_architecture($architecture_id) {
        $r = self::load();
        foreach (($r['architectures'] ?? []) as $architecture) {
            if (($architecture['architecture_id'] ?? '') === $architecture_id) return $architecture;
        }
        return null;
    }

    public static function get_resources($country_id = null, $service_need = null) {
        $r = self::load();
        $out = [];
        $resolved_country = $country_id ? self::resolve_country_id($country_id) : '';
        if ($country_id && $resolved_country === '') return [];
        foreach (($r['resources'] ?? []) as $resource) {
            if ($resolved_country && ($resource['country_id'] ?? '') !== $resolved_country) continue;
            if ($service_need && !in_array($service_need, $resource['service_types'] ?? [], true)) continue;
            $out[] = $resource;
        }
        return $out;
    }

    public static function get_verification($verification_id) {
        $r = self::load();
        foreach (($r['verification_records'] ?? []) as $record) {
            if (($record['verification_id'] ?? '') === $verification_id) return $record;
        }
        return null;
    }

    public static function source_urls_valid($urls) {
        if (!is_array($urls) || empty($urls)) return false;
        foreach ($urls as $url) {
            if (!is_string($url) || filter_var($url, FILTER_VALIDATE_URL) === false) return false;
            $parts = parse_url($url);
            if (!is_array($parts) || strtolower((string)($parts['scheme'] ?? '')) !== 'https' || empty($parts['host'])) return false;
        }
        return true;
    }

    public static function valid_iso_date($value) {
        if (!is_string($value) || !preg_match('/^\d{4}-\d{2}-\d{2}$/', $value)) return false;
        $parts = explode('-', $value);
        return count($parts) === 3 && checkdate((int)$parts[1], (int)$parts[2], (int)$parts[0]);
    }

    public static function verification_provenance_valid($record, $resource_id) {
        if (!is_array($record) || !is_array($record['resource_ids'] ?? null)) return false;
        foreach (['verification_id','authority_level','verification_scope','source','evidence_type'] as $key) {
            if (empty($record[$key])) return false;
        }
        if (!in_array((string)$resource_id, $record['resource_ids'], true)) return false;
        if (!self::source_urls_valid($record['source_urls'] ?? null)) return false;
        return true;
    }

    public static function get_overrides() {
        $r = self::load();
        return $r['regional_overrides'] ?? [];
    }

    public static function validate_structure($data) {
        if (!is_array($data)) return false;
        foreach (['registry_version','schema_version','countries','architectures','resources','verification_records'] as $key) {
            if (!array_key_exists($key, $data)) return false;
        }
        if (!is_string($data['registry_version']) || trim($data['registry_version']) === '' ||
            !is_string($data['schema_version']) || trim($data['schema_version']) === '') return false;
        foreach (['countries','architectures','resources','verification_records'] as $collection) {
            if (!is_array($data[$collection])) return false;
            foreach ($data[$collection] as $row) {
                if (!is_array($row)) return false;
            }
        }

        foreach ($data['countries'] as $country) {
            foreach (['country_id','iso2','name','emergency_architecture_id','status'] as $key) {
                if (!isset($country[$key]) || !is_string($country[$key]) || trim($country[$key]) === '') return false;
            }
            if (isset($country['aliases'])) {
                if (!is_array($country['aliases'])) return false;
                foreach ($country['aliases'] as $alias) {
                    if (!is_string($alias) || trim($alias) === '') return false;
                }
            }
        }

        foreach ($data['architectures'] as $architecture) {
            foreach (['architecture_id','architecture_type'] as $key) {
                if (!isset($architecture[$key]) || !is_string($architecture[$key]) || trim($architecture[$key]) === '') return false;
            }
            if (!isset($architecture['services']) || !is_array($architecture['services']) || empty($architecture['services'])) return false;
            foreach ($architecture['services'] as $service) {
                if (!is_string($service) || trim($service) === '') return false;
            }
        }

        foreach ($data['verification_records'] as $record) {
            foreach (['verification_id','status','authority_level','verification_scope','verified_at','review_due','source','evidence_type'] as $key) {
                if (!isset($record[$key]) || !is_string($record[$key]) || trim($record[$key]) === '') return false;
            }
            if (!isset($record['resource_ids']) || !is_array($record['resource_ids']) || empty($record['resource_ids'])) return false;
            foreach ($record['resource_ids'] as $resource_id) {
                if (!is_string($resource_id) || trim($resource_id) === '') return false;
            }
            if (!isset($record['source_urls']) || !is_array($record['source_urls'])) return false;
            foreach ($record['source_urls'] as $source_url) {
                if (!is_string($source_url) || trim($source_url) === '') return false;
            }
            if (($record['status'] ?? '') === 'verified' && empty($record['source_urls'])) return false;
            if (!in_array(($record['status'] ?? ''), ['verified','unverified','rejected'], true)) return false;
        }

        foreach ($data['resources'] as $resource) {
            foreach (['resource_id','country_id','number','display_name','verification_id','status','coverage'] as $key) {
                if (!isset($resource[$key]) || !is_string($resource[$key]) || trim($resource[$key]) === '') return false;
            }
            if (!isset($resource['service_types']) || !is_array($resource['service_types']) || empty($resource['service_types'])) return false;
            foreach ($resource['service_types'] as $service) {
                if (!is_string($service) || trim($service) === '') return false;
            }
            foreach (['region_id','equivalence_group','resource_relationship','access_method'] as $key) {
                if (array_key_exists($key, $resource) && $resource[$key] !== null &&
                    (!is_string($resource[$key]) || trim($resource[$key]) === '')) return false;
            }
        }
        return true;
    }

    /**
     * Validate equivalence groups as complete registry-level units.
     * A group cannot be made callable by selecting only a surviving subset.
     */
    public static function validate_equivalence_groups($data) {
        $groups = [];
        $verification_by_id = [];
        foreach (($data['verification_records'] ?? []) as $record) {
            if (is_array($record) && isset($record['verification_id'])) {
                $verification_by_id[$record['verification_id']] = $record;
            }
        }
        foreach (($data['resources'] ?? []) as $resource) {
            if (!is_array($resource) || empty($resource['resource_id'])) continue;
            $group = trim((string)($resource['equivalence_group'] ?? ''));
            if ($group !== '') $groups[$group][] = $resource;
        }

        foreach ($groups as $group_id => $members) {
            if (count($members) < 2) {
                return ['valid' => false, 'error' => 'Equivalence group must contain at least two resources: ' . $group_id];
            }
            $country = strtoupper((string)($members[0]['country_id'] ?? ''));
            $verification_id = (string)($members[0]['verification_id'] ?? '');
            $coverage = (string)($members[0]['coverage'] ?? '');
            $region = strtoupper((string)($members[0]['region_id'] ?? ''));
            $status = (string)($members[0]['status'] ?? '');
            $initial_services = $members[0]['service_types'] ?? null;
            if (!is_array($initial_services) || empty($initial_services)) {
                return ['valid' => false, 'error' => 'Equivalence group member has no valid service type list: ' . $group_id];
            }
            foreach ($initial_services as $service) {
                if (!is_string($service) || trim($service) === '') {
                    return ['valid' => false, 'error' => 'Equivalence group contains an invalid service type: ' . $group_id];
                }
            }
            $common_services = array_values(array_unique($initial_services));
            $member_ids = [];
            $destinations = [];

            foreach ($members as $member) {
                $resource_id = (string)($member['resource_id'] ?? '');
                if ($resource_id === '' || isset($member_ids[$resource_id])) {
                    return ['valid' => false, 'error' => 'Equivalence group contains duplicate or empty resource IDs: ' . $group_id];
                }
                $member_ids[$resource_id] = true;
                if ((string)($member['resource_relationship'] ?? '') !== 'equivalent') {
                    return ['valid' => false, 'error' => 'Equivalence group member must explicitly declare an equivalent relationship: ' . $group_id];
                }
                if (strtoupper((string)($member['country_id'] ?? '')) !== $country) {
                    return ['valid' => false, 'error' => 'Equivalence group crosses country boundaries: ' . $group_id];
                }
                if ((string)($member['verification_id'] ?? '') !== $verification_id) {
                    return ['valid' => false, 'error' => 'Equivalence group must share one verification record: ' . $group_id];
                }
                if ((string)($member['coverage'] ?? '') !== $coverage ||
                    strtoupper((string)($member['region_id'] ?? '')) !== $region) {
                    return ['valid' => false, 'error' => 'Equivalence group has incompatible geographic coverage: ' . $group_id];
                }
                if ((string)($member['status'] ?? '') !== $status) {
                    return ['valid' => false, 'error' => 'Equivalence group has mixed resource status: ' . $group_id];
                }
                $services = $member['service_types'] ?? null;
                if (!is_array($services) || empty($services)) {
                    return ['valid' => false, 'error' => 'Equivalence group member has no service types: ' . $group_id];
                }
                foreach ($services as $service) {
                    if (!is_string($service) || trim($service) === '') {
                        return ['valid' => false, 'error' => 'Equivalence group contains an invalid service type: ' . $group_id];
                    }
                }
                $common_services = array_values(array_intersect($common_services, $services));

                $method = (string)($member['access_method'] ?? '');
                if ($method !== 'telephone') {
                    return ['valid' => false, 'error' => 'Equivalence group uses an unsupported destination method: ' . $group_id];
                }
                $number = trim((string)($member['number'] ?? ''));
                $normalized = preg_replace('/[\\s().-]/', '', $number);
                if ($normalized === '' || !preg_match('/^\\+?[0-9]+$/', $normalized)) {
                    return ['valid' => false, 'error' => 'Equivalence group has an invalid telephone destination: ' . $group_id];
                }
                if (isset($destinations[$normalized])) {
                    return ['valid' => false, 'error' => 'Equivalence group contains duplicate normalized destinations: ' . $group_id];
                }
                $destinations[$normalized] = true;
            }

            if (empty($common_services)) {
                return ['valid' => false, 'error' => 'Equivalence group has no common service type: ' . $group_id];
            }
            if ($verification_id === '' || !isset($verification_by_id[$verification_id])) {
                return ['valid' => false, 'error' => 'Equivalence group has no shared verification record: ' . $group_id];
            }

            $mapped = $verification_by_id[$verification_id]['resource_ids'] ?? null;
            if (!is_array($mapped) || count($mapped) !== count($member_ids)) {
                return ['valid' => false, 'error' => 'Equivalence group verification mapping is not the complete group membership: ' . $group_id];
            }
            $mapped_ids = [];
            foreach ($mapped as $mapped_id) {
                if (!is_string($mapped_id) || isset($mapped_ids[$mapped_id]) || !isset($member_ids[$mapped_id])) {
                    return ['valid' => false, 'error' => 'Equivalence group verification mapping contains an invalid member: ' . $group_id];
                }
                $mapped_ids[$mapped_id] = true;
            }
            if (count($mapped_ids) !== count($member_ids)) {
                return ['valid' => false, 'error' => 'Equivalence group verification mapping omits a member: ' . $group_id];
            }
        }

        return ['valid' => true, 'error' => null];
    }

    public static function validate_candidate($data) {
        if (!self::validate_structure($data)) return ['valid' => false, 'error' => 'Invalid registry structure.'];
        if (($data['schema_version'] ?? '') !== '0.2') return ['valid' => false, 'error' => 'Unsupported schema version.'];
        if (!preg_match('/^\d{4}\.\d{2}\.\d{2}\.\d{3}$/', (string)($data['registry_version'] ?? ''))) {
            return ['valid' => false, 'error' => 'Invalid registry version.'];
        }

        $country_ids = [];
        foreach ($data['countries'] as $country) {
            foreach (['country_id','iso2','name','emergency_architecture_id','status'] as $key) {
                if (empty($country[$key])) return ['valid' => false, 'error' => 'Country missing required fields.'];
            }
            $country_id = strtoupper((string)$country['country_id']);
            if (isset($country_ids[$country_id])) return ['valid' => false, 'error' => 'Duplicate country ID.'];
            if (!preg_match('/^[A-Z]{2}$/', $country_id)) return ['valid' => false, 'error' => 'Invalid country ID.'];
            if (strtoupper((string)$country['iso2']) !== $country_id) return ['valid' => false, 'error' => 'Country ISO2 mismatch.'];
            if (($country['status'] ?? '') !== 'active') return ['valid' => false, 'error' => 'Country is not active.'];
            if (isset($country['aliases']) && !is_array($country['aliases'])) return ['valid' => false, 'error' => 'Country aliases must be an array.'];
            $country_ids[$country_id] = true;
        }

        $architecture_ids = [];
        foreach ($data['architectures'] as $architecture) {
            if (empty($architecture['architecture_id']) || empty($architecture['architecture_type']) || empty($architecture['services']) || !is_array($architecture['services'])) {
                return ['valid' => false, 'error' => 'Architecture missing required fields.'];
            }
            if (isset($architecture_ids[$architecture['architecture_id']])) return ['valid' => false, 'error' => 'Duplicate architecture ID.'];
            $architecture_ids[$architecture['architecture_id']] = true;
        }

        foreach ($data['countries'] as $country) {
            if (!isset($architecture_ids[$country['emergency_architecture_id']])) return ['valid' => false, 'error' => 'Country references unknown architecture.'];
        }

        $verification_ids = [];
        $verification_records = [];
        foreach ($data['verification_records'] as $record) {
            if (!is_array($record)) return ['valid' => false, 'error' => 'Verification record must be an object.'];
            foreach (['verification_id','status','authority_level','verification_scope','verified_at','review_due','source','resource_ids','source_urls'] as $key) {
                if (!array_key_exists($key, $record) || (is_string($record[$key]) && trim($record[$key]) === '') || $record[$key] === null) {
                    return ['valid' => false, 'error' => 'Verification record missing required fields.'];
                }
            }
            if (isset($verification_ids[$record['verification_id']])) return ['valid' => false, 'error' => 'Duplicate verification ID.'];
            if (!in_array($record['status'], ['verified','unverified','rejected'], true)) return ['valid' => false, 'error' => 'Verification record has invalid status.'];
            if (!self::valid_iso_date((string)$record['verified_at'])) {
                return ['valid' => false, 'error' => 'Verification record has invalid verified_at date.'];
            }
            if (!self::valid_iso_date((string)$record['review_due']) || $record['review_due'] < $record['verified_at']) {
                return ['valid' => false, 'error' => 'Verification record has invalid review_due date.'];
            }
            if (!is_array($record['resource_ids']) || empty($record['resource_ids'])) return ['valid' => false, 'error' => 'Verification record must map to one or more resource IDs.'];
            foreach ($record['resource_ids'] as $resource_id) {
                if (!is_string($resource_id) || trim($resource_id) === '') return ['valid' => false, 'error' => 'Verification record has an invalid resource ID mapping.'];
            }
            if ($record['status'] === 'verified' && !self::source_urls_valid($record['source_urls'])) return ['valid' => false, 'error' => 'Verified record must contain valid HTTPS source URLs.'];
            $verification_ids[$record['verification_id']] = true;
            $verification_records[$record['verification_id']] = $record;
        }

        $resource_ids = [];
        foreach ($data['resources'] as $resource) {
            foreach (['resource_id','country_id','number','display_name','verification_id','status','coverage'] as $key) {
                if (empty($resource[$key])) return ['valid' => false, 'error' => 'Resource missing required fields.'];
            }
            if (isset($resource_ids[$resource['resource_id']])) return ['valid' => false, 'error' => 'Duplicate resource ID.'];
            $resource_ids[$resource['resource_id']] = true;
            if (!isset($country_ids[strtoupper((string)$resource['country_id'])])) return ['valid' => false, 'error' => 'Resource references unknown country.'];
            if (!is_array($resource['service_types'] ?? null) || empty($resource['service_types'])) return ['valid' => false, 'error' => 'Resource has no service types.'];
            if (!isset($verification_ids[$resource['verification_id']])) return ['valid' => false, 'error' => 'Resource has no verification record.'];
            $resource_verification = $verification_records[$resource['verification_id']];
            if (!in_array((string)$resource['resource_id'], $resource_verification['resource_ids'], true)) {
                return ['valid' => false, 'error' => 'Resource is not explicitly mapped to its verification record.'];
            }
            if (($resource_verification['status'] ?? '') === 'verified' &&
                !self::verification_provenance_valid($resource_verification, $resource['resource_id'])) {
                return ['valid' => false, 'error' => 'Verified resource is not explicitly mapped to qualifying provenance.'];
            }
            if (!in_array($resource['status'], ['active','retired'], true)) return ['valid' => false, 'error' => 'Resource has invalid status.'];
            if (!in_array($resource['coverage'], ['national','regional','local'], true)) return ['valid' => false, 'error' => 'Resource has invalid coverage.'];
            if (($resource['coverage'] !== 'national') && empty($resource['region_id'])) return ['valid' => false, 'error' => 'Regional or local resource missing region ID.'];
        }

        foreach ($verification_records as $verification_id => $record) {
            $mapped_ids = [];
            foreach ($record['resource_ids'] as $mapped_resource_id) {
                if (!isset($resource_ids[$mapped_resource_id])) return ['valid' => false, 'error' => 'Verification record references an unknown resource.'];
                if (isset($mapped_ids[$mapped_resource_id])) return ['valid' => false, 'error' => 'Verification record contains a duplicate resource mapping.'];
                $mapped_ids[$mapped_resource_id] = true;
                $mapped_resource = null;
                foreach ($data['resources'] as $candidate_resource) {
                    if (($candidate_resource['resource_id'] ?? null) === $mapped_resource_id) {
                        $mapped_resource = $candidate_resource;
                        break;
                    }
                }
                if (!is_array($mapped_resource) || ($mapped_resource['verification_id'] ?? null) !== $verification_id) {
                    return ['valid' => false, 'error' => 'Verification mapping does not match the resource verification reference.'];
                }
            }
        }

        $equivalence_validation = self::validate_equivalence_groups($data);
        if (empty($equivalence_validation['valid'])) return $equivalence_validation;

        return ['valid' => true, 'error' => null];
    }
}
