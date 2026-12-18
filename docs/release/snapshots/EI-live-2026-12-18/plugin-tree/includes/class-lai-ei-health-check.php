<?php
if (!defined('ABSPATH')) exit;

/**
 * Read-only registry freshness governance. This never changes visitor-facing
 * emergency resources; it only classifies records for administrative review.
 */
class LAEI_Health_Check {
    const CRON_HOOK = 'laei_registry_health_check';
    const OPTION_LAST_RUN = 'laei_health_last_run';
    const OPTION_LAST_REPORT = 'laei_health_last_report';

    public static function init() {
        add_filter('cron_schedules', [__CLASS__, 'cron_schedule']);
        add_action(self::CRON_HOOK, [__CLASS__, 'scheduled_check']);
    }

    public static function cron_schedule($schedules) {
        if (!isset($schedules['laei_monthly'])) {
            $schedules['laei_monthly'] = [
                'interval' => 30 * DAY_IN_SECONDS,
                'display' => __('Every 30 days', 'living-archive-emergency-intelligence')
            ];
        }
        return $schedules;
    }

    public static function activate() {
        if (!wp_next_scheduled(self::CRON_HOOK)) {
            wp_schedule_event(time() + HOUR_IN_SECONDS, 'laei_monthly', self::CRON_HOOK);
        }
    }

    public static function deactivate() {
        wp_clear_scheduled_hook(self::CRON_HOOK);
    }

    public static function scheduled_check() { return self::run(); }

    public static function run() {
        $registry = LAEI_Registry::get();
        if (!is_array($registry)) {
            return ['ran_at'=>gmdate('c'),'counts'=>['current'=>0,'due_soon'=>0,'overdue'=>0,'incomplete'=>0],'records'=>[],'action_required'=>true,'error'=>'Registry unavailable'];
        }
        $now = time();
        $counts = ['current'=>0,'due_soon'=>0,'overdue'=>0,'incomplete'=>0];
        $records = [];

        foreach (($registry['verification_records'] ?? []) as $v) {
            $id = $v['verification_id'] ?? '';
            $due = !empty($v['review_due']) ? strtotime($v['review_due'] . ' 23:59:59 UTC') : false;
            $last = !empty($v['last_verified']) ? strtotime($v['last_verified'] . ' UTC') : (!empty($v['verified_at']) ? strtotime($v['verified_at'] . ' UTC') : false);
            if (!$id || !$last || !$due || ($v['status'] ?? '') !== 'verified') {
                $state='incomplete';
            } elseif ($due < $now) {
                $state='overdue';
            } elseif (($due - $now) <= 30 * DAY_IN_SECONDS) {
                $state='due_soon';
            } else {
                $state='current';
            }
            $counts[$state]++;
            $records[]=['verification_id'=>$id,'state'=>$state,'last_verified'=>$last?gmdate('Y-m-d',$last):null,'review_due'=>$due?gmdate('Y-m-d',$due):null,'source'=>$v['source']??''];
        }
        $report=['ran_at'=>gmdate('c'),'counts'=>$counts,'records'=>$records,'action_required'=>($counts['overdue']+$counts['incomplete'])>0];
        update_option(self::OPTION_LAST_RUN,$now,false);
        update_option(self::OPTION_LAST_REPORT,$report,false);
        return $report;
    }

    public static function report() {
        $report=get_option(self::OPTION_LAST_REPORT,null);
        return is_array($report)?$report:self::run();
    }
}