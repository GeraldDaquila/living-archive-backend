<?php
if (!defined('ABSPATH')) exit;

class LAEI_API {
    public static function init() {
        add_action('rest_api_init', [__CLASS__, 'routes']);
    }

    public static function routes() {
        register_rest_route('living-archive/emergency/v1', '/status', [
            'methods' => WP_REST_Server::READABLE,
            'callback' => [__CLASS__, 'status'],
            'permission_callback' => '__return_true',
        ]);
        register_rest_route('living-archive/emergency/v1', '/resolve', [
            'methods' => WP_REST_Server::CREATABLE,
            'callback' => [__CLASS__, 'resolve'],
            'permission_callback' => '__return_true',
            'args' => [
                'service_need' => ['required' => true, 'type' => 'string'],
                'safety_state' => ['required' => false, 'type' => 'string'],
                'location' => ['required' => false, 'type' => 'object'],
            ],
        ]);
    }

    public static function status() {
        return rest_ensure_response([
            'plugin_version' => LAEI_VERSION,
            'registry_version' => LAEI_Registry::version(),
            'last_checked' => get_option(LAEI_Update_Manager::OPTION_LAST_CHECK, 0),
            'last_success' => get_option(LAEI_Update_Manager::OPTION_LAST_SUCCESS, 0),
            'last_result' => get_option(LAEI_Update_Manager::OPTION_LAST_RESULT, null),
        ]);
    }

    public static function resolve(WP_REST_Request $request) {
        $service = sanitize_key($request->get_param('service_need'));
        $safety = sanitize_key($request->get_param('safety_state') ?: 'unknown');
        $location = $request->get_param('location');
        if (!is_array($location)) $location = [];

        // Country inference is advisory only. The frontend must still ask the
        // visitor to confirm before a local resource is presented. Cloudflare's
        // country header, when available, is stronger evidence than a browser
        // timezone and is especially useful when a visitor is travelling or
        // using a VPN.
        $has_country = !empty($location['explicit_country']) || !empty($location['browser_country']) || !empty($location['ip_country']);
        if (!$has_country) {
            $cf_country = strtoupper(sanitize_text_field($_SERVER['HTTP_CF_IPCOUNTRY'] ?? ''));
            if ($cf_country === 'XX' || $cf_country === 'T1') $cf_country = '';
            $ip = self::client_ip();
            $ip_country = $ip ? self::lookup_country($ip) : '';
            if ($ip_country) {
                $location['ip_country'] = $ip_country;
            } elseif ($cf_country) {
                $location['ip_country'] = $cf_country;
            }
        }
        return rest_ensure_response(LAEI_Engine::resolve($service, $location, $safety));
    }
    private static function client_ip() {
        foreach ([$_SERVER['HTTP_CF_CONNECTING_IP'] ?? '', $_SERVER['HTTP_X_FORWARDED_FOR'] ?? '', $_SERVER['HTTP_X_REAL_IP'] ?? '', $_SERVER['REMOTE_ADDR'] ?? ''] as $candidate) {
            foreach (explode(',', (string)$candidate) as $part) {
                $ip = trim($part);
                if (filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE)) return $ip;
            }
        }
        return '';
    }

    private static function lookup_country($ip) {
        $key = 'laei_geo_' . md5($ip);
        $cached = get_transient($key);
        if (is_string($cached) && $cached !== '') return $cached;
        $response = wp_remote_get('https://ipwho.is/' . rawurlencode($ip), ['timeout' => 2, 'redirection' => 0, 'headers' => ['Accept' => 'application/json']]);
        if (is_wp_error($response) || wp_remote_retrieve_response_code($response) !== 200) return '';
        $data = json_decode(wp_remote_retrieve_body($response), true);
        $country = strtoupper(sanitize_text_field($data['country_code'] ?? ''));
        if (preg_match('/^[A-Z]{2}$/', $country)) {
            set_transient($key, $country, HOUR_IN_SECONDS);
            return $country;
        }
        return '';
    }
}