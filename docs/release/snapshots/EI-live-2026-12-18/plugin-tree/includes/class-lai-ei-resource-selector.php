<?php
if (!defined('ABSPATH')) exit;

class LAEI_Resource_Selector {
    public static function select($service_need, $location, $safety_state = 'unknown') {
        $service_need = sanitize_key($service_need);
        $country = strtoupper((string)($location['location']['country']['value'] ?? ''));
        $status = $location['resolution_status'] ?? 'UNKNOWN';

        if (!$country || in_array($status, ['UNKNOWN', 'REFUSED'], true)) {
            return self::fallback($status);
        }

        $candidates = LAEI_Registry::get_resources($country, $service_need);
        if (!$candidates && $service_need === 'emergency') {
            $candidates = LAEI_Registry::get_resources($country, 'general_emergency');
        }

        $eligible = [];
        foreach ($candidates as $resource) {
            $verification = LAEI_Registry::get_verification($resource['verification_id'] ?? '');
            if (($verification['status'] ?? '') !== 'verified') continue;
            if (($resource['status'] ?? '') !== 'active') continue;
            if (!self::coverage_applies($resource, $location)) continue;
            $resource['_verification'] = $verification;
            $eligible[] = $resource;
        }

        if (!$eligible) return self::fallback($status);

        // Crisis presentation is intentionally minimalist. For an immediate
        // emergency, prefer a genuine unified number. If the country has no
        // unified route, prefer medical/ambulance help over police or fire.
        if ($service_need === 'general_emergency') {
            usort($eligible, function($a, $b) {
                $rank = function($r) {
                    $types = $r['service_types'] ?? [];
                    if (in_array('general_emergency', $types, true)) return 0;
                    if (in_array('medical', $types, true) || in_array('rescue', $types, true)) return 1;
                    if (in_array('police', $types, true)) return 2;
                    if (in_array('fire', $types, true)) return 3;
                    return 4;
                };
                $ra = $rank($a); $rb = $rank($b);
                if ($ra !== $rb) return $ra <=> $rb;
                return (int)($b['presentation_priority'] ?? 0) <=> (int)($a['presentation_priority'] ?? 0);
            });
        } else {
            usort($eligible, function($a, $b) {
                return (int)($b['presentation_priority'] ?? 0) <=> (int)($a['presentation_priority'] ?? 0);
            });
        }

        // The registry may retain the complete national emergency architecture,
        // but this visitor flow presents one intentional route at a time.
        $primary = $eligible[0];
        $secondary = [];
        return [
            'selection_status' => 'SELECTED',
            'primary' => $primary,
            'secondary' => $secondary,
            'location' => $location,
            'resource_selection_confidence' => $location['resource_selection_confidence'] ?? 'unknown',
        ];
    }

    private static function coverage_applies($resource, $location) {
        $coverage = $resource['coverage'] ?? 'national';
        if ($coverage === 'national') return true;
        $region = strtoupper((string)($location['location']['region']['value'] ?? ''));
        return $region !== '' && strtoupper((string)($resource['region_id'] ?? '')) === $region;
    }

    private static function fallback($status) {
        return [
            'selection_status' => $status === 'UNKNOWN' ? 'LOCATION_REQUIRED' : 'FALLBACK_GENERAL_EMERGENCY',
            'primary' => null,
            'secondary' => [],
            'location' => null,
        ];
    }
}
