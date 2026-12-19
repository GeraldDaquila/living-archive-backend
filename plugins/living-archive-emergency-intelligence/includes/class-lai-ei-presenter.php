<?php
if (!defined('ABSPATH')) exit;

class LAEI_Presenter {
    public static function present($selection, $policy = 'acute_emergency') {
        $status = $selection['selection_status'] ?? 'FALLBACK_GENERAL_EMERGENCY';
        if ($status === 'SELECTED') {
            $r = $selection['primary'];
            $number = sanitize_text_field($r['number'] ?? '');
            $name = sanitize_text_field($r['display_name'] ?? 'Emergency Services');
            $location_text = self::location_text($selection['location'] ?? null);
            $secondary = [];
            foreach (array_slice(($selection['secondary'] ?? []), 0, 2) as $alternative) {
                if (!is_array($alternative)) continue;
                $alternative_number = sanitize_text_field($alternative['number'] ?? '');
                if ($alternative_number === '' || $alternative_number === $number) continue;
                $alternative_name = sanitize_text_field($alternative['display_name'] ?? 'Alternative emergency service');
                $secondary[] = [
                    'title' => $alternative_name,
                    'phone' => $alternative_number,
                    'action' => ['type' => 'tel', 'value' => $alternative_number, 'label' => 'Call ' . $alternative_number],
                ];
            }
            return [
                'title' => $name . ' — ' . $number,
                'primary_action' => 'Call ' . $number,
                'secondary' => $secondary,
                'location_text' => $location_text,
                'supporting_text' => $location_text ? 'If you can, tell them your location when they answer.' : '',
                'actions' => $number ? [['type' => 'tel', 'value' => $number, 'label' => 'Call ' . $number]] : [],
            ];
        }
        if ($status === 'MULTIPLE_EQUIVALENT') {
            $members = $selection['primary'] ?? null;
            $group_id = trim((string)($selection['equivalence_group'] ?? ''));
            if (!is_array($members) || count($members) < 2 || $group_id === '') {
                return self::safe_fallback();
            }
            $parts = [];
            $actions = [];
            $destinations = [];
            $resource_ids = [];
            foreach ($members as $resource) {
                if (!is_array($resource) || (string)($resource['equivalence_group'] ?? '') !== $group_id ||
                    (string)($resource['resource_relationship'] ?? '') !== 'equivalent' ||
                    (string)($resource['access_method'] ?? '') !== 'telephone') {
                    return self::safe_fallback();
                }
                $resource_id = trim((string)($resource['resource_id'] ?? ''));
                $number = sanitize_text_field($resource['number'] ?? '');
                $normalized = preg_replace('/[\\s().-]/', '', $number);
                if ($resource_id === '' || isset($resource_ids[$resource_id]) || $number === '' ||
                    !preg_match('/^\\+?[0-9]+$/', $normalized) || isset($destinations[$normalized])) {
                    return self::safe_fallback();
                }
                $resource_ids[$resource_id] = true;
                $destinations[$normalized] = true;
                $parts[] = $number;
                $actions[] = ['type' => 'tel', 'value' => $number, 'label' => 'Call ' . $number];
            }
            $numbers = implode(' or ', $parts);
            return [
                'title' => 'Emergency — ' . $numbers,
                'primary_action' => 'Call ' . $numbers,
                'secondary' => [],
                'location_text' => self::location_text($selection['location'] ?? null),
                'supporting_text' => '',
                'actions' => $actions,
            ];
        }
        if ($status === 'LOCATION_REQUIRED') {
            return [
                'title' => 'Emergency assistance',
                'primary_action' => '',
                'secondary' => [],
                'location_text' => '',
                'supporting_text' => 'I want to make sure I give you the right local number. What country are you in right now?',
                'actions' => [],
            ];
        }
        return [
            'title' => 'Emergency assistance',
            'primary_action' => '',
            'secondary' => [],
            'location_text' => '',
            'supporting_text' => 'If you may be in immediate danger, please contact your local emergency service now or go to the nearest emergency department.',
            'actions' => [],
        ];
    }

    private static function safe_fallback() {
        return [
            'title' => 'Emergency assistance',
            'primary_action' => '',
            'secondary' => [],
            'location_text' => '',
            'supporting_text' => 'If you may be in immediate danger, please contact your local emergency service now or go to the nearest emergency department.',
            'actions' => [],
        ];
    }

    private static function location_text($location) {
        if (!$location || !isset($location['location'])) return '';
        $l = $location['location'];
        $parts = [];
        foreach (['locality','province','region','country'] as $key) {
            $v = $l[$key]['value'] ?? '';
            if ($v) $parts[] = sanitize_text_field($v);
        }
        if (!$parts) return '';
        return 'Your current location appears to be: ' . implode(', ', $parts);
    }
}
