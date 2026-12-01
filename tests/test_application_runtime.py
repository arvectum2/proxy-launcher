import pathlib
import tempfile
import unittest
from unittest import mock

import application_runtime
import proxy_core as core


class ApplicationRuntimeTests(unittest.TestCase):
    def test_functions_are_owned_by_canonical_module(self):
        for name in (
            "_ensure_local_files",
            "_cmd_start",
            "_cmd_stop",
            "_cmd_rollback",
            "_cmd_status",
            "main",
        ):
            self.assertEqual(getattr(core, name).__module__, "application_runtime")

    def test_bundled_defaults_copy_only_after_state_ready(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            bundled = root / "bundle"
            state = root / "state"
            bundled.mkdir()
            state.mkdir()
            (bundled / "no_proxy.txt").write_text("example.test\n", encoding="utf-8")
            (bundled / "proxy_settings.json").write_text("{}\n", encoding="utf-8")

            with mock.patch.object(core, "ensure_state_ready", return_value=True), \
                 mock.patch.object(core, "data_dir", return_value=str(state)), \
                 mock.patch.object(application_runtime.sys, "frozen", True, create=True), \
                 mock.patch.object(application_runtime.sys, "_MEIPASS", str(bundled), create=True):
                self.assertTrue(core._ensure_local_files())

            self.assertEqual(
                (state / "no_proxy.txt").read_text(encoding="utf-8"),
                "example.test\n",
            )
            self.assertEqual(
                (state / "proxy_settings.json").read_text(encoding="utf-8"),
                "{}\n",
            )

    def test_main_handoff_precedes_state_or_run_mutation(self):
        with mock.patch.object(application_runtime.sys, "argv", ["proxy_core.py", "--start"]), \
             mock.patch.object(core, "handoff_to_stable_copy", return_value=True) as handoff, \
             mock.patch.object(core, "_ensure_local_files") as bootstrap, \
             mock.patch.object(core, "repair_portable_run_entries") as repair, \
             mock.patch("builtins.print"):
            self.assertEqual(core.main(), 0)
        handoff.assert_called_once_with(["--start"])
        bootstrap.assert_not_called()
        repair.assert_not_called()

    def test_main_state_failure_blocks_run_entry_repair(self):
        with mock.patch.object(application_runtime.sys, "argv", ["proxy_core.py", "--status"]), \
             mock.patch.object(core, "handoff_to_stable_copy") as handoff, \
             mock.patch.object(core, "_ensure_local_files", return_value=False), \
             mock.patch.object(core, "repair_portable_run_entries") as repair, \
             mock.patch("builtins.print"):
            self.assertEqual(core.main(), 1)
        handoff.assert_not_called()
        repair.assert_not_called()

    def test_start_without_upstream_fails_before_process_or_network_mutation(self):
        settings = dict(core.DEFAULT_SETTINGS)
        settings["upstream"] = [{"host": "", "port": 8000, "username": "", "password": ""}]
        with mock.patch.object(core, "load_settings", return_value=settings), \
             mock.patch.object(core, "is_running") as running, \
             mock.patch.object(core, "ProxyCore") as proxy_core, \
             mock.patch.object(core, "enable_system_proxy") as enable, \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_start(), 2)
        running.assert_not_called()
        proxy_core.assert_not_called()
        enable.assert_not_called()

    def test_start_enable_failure_stops_proxy_and_removes_pid(self):
        settings = dict(core.DEFAULT_SETTINGS)
        settings["upstream"] = [{"host": "proxy.test", "port": 8000, "username": "", "password": ""}]
        proxy = mock.Mock()
        proxy.start.return_value = (True, "OK")
        with mock.patch.object(core, "load_settings", return_value=settings), \
             mock.patch.object(core, "is_running", return_value=False), \
             mock.patch.object(core, "proxy_listener_active", return_value=False), \
             mock.patch.object(core, "load_application_exclusions", return_value=()), \
             mock.patch.object(application_runtime, "_restore_windows_application_routing", return_value=True), \
             mock.patch.object(core, "ProxyCore", return_value=proxy), \
             mock.patch.object(core, "_write_pid") as write_pid, \
             mock.patch.object(core, "enable_system_proxy", return_value=False), \
             mock.patch.object(core, "_remove_pid") as remove_pid, \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_start(), 1)
        write_pid.assert_called_once_with()
        proxy.stop.assert_called_once_with()
        remove_pid.assert_called_once_with(application_runtime.os.getpid())

    def test_successful_start_always_stops_and_removes_pid_on_interrupt(self):
        settings = dict(core.DEFAULT_SETTINGS)
        settings["upstream"] = [{"host": "proxy.test", "port": 8000, "username": "", "password": ""}]
        stop_event = mock.Mock()
        stop_event.wait.side_effect = KeyboardInterrupt
        proxy = mock.Mock(_stop=stop_event)
        proxy.start.return_value = (True, "OK")
        with mock.patch.object(application_runtime.sys, "platform", "linux"), \
             mock.patch.object(core, "load_settings", return_value=settings), \
             mock.patch.object(core, "is_running", return_value=False), \
             mock.patch.object(core, "proxy_listener_active", return_value=False), \
             mock.patch.object(core, "load_application_exclusions", return_value=()), \
             mock.patch.object(application_runtime, "_restore_windows_application_routing", return_value=True), \
             mock.patch.object(core, "ProxyCore", return_value=proxy), \
             mock.patch.object(core, "_write_pid") as write_pid, \
             mock.patch.object(core, "enable_system_proxy", return_value=True), \
             mock.patch.object(core, "_remove_pid") as remove_pid, \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_start(), 0)
        write_pid.assert_called_once_with()
        stop_event.wait.assert_called_once_with(3600)
        proxy.stop.assert_called_once_with()
        remove_pid.assert_called_once_with(application_runtime.os.getpid())

    def test_windows_start_refuses_unverified_listener_before_routing_mutation(self):
        settings = dict(core.DEFAULT_SETTINGS, upstream=[{"host": "fixture.invalid"}])
        with mock.patch.object(core, "load_settings", return_value=settings), \
             mock.patch.object(core, "is_windows", return_value=True), \
             mock.patch.object(core, "is_running", return_value=False), \
             mock.patch.object(core, "proxy_listener_active", return_value=True), \
             mock.patch.object(application_runtime, "_restore_windows_application_routing") as restore, \
             mock.patch.object(core, "ProxyCore") as proxy, \
             mock.patch.object(core, "enable_system_proxy") as enable, \
             mock.patch.object(core, "_log"), mock.patch("builtins.print"):
            self.assertEqual(core._cmd_start(), 1)
        restore.assert_not_called()
        proxy.assert_not_called()
        enable.assert_not_called()

    def test_windows_existing_owned_session_does_not_restore_active_routing(self):
        settings = dict(core.DEFAULT_SETTINGS, upstream=[{"host": "fixture.invalid"}])
        with mock.patch.object(core, "load_settings", return_value=settings), \
             mock.patch.object(core, "is_windows", return_value=True), \
             mock.patch.object(core, "is_running", return_value=True), \
             mock.patch("windows_windivert_controller.routing_session_health", return_value="not_required"), \
             mock.patch.object(application_runtime, "_restore_windows_application_routing") as restore, \
             mock.patch.object(core, "ProxyCore") as proxy, \
             mock.patch.object(core, "enable_system_proxy", return_value=True), \
             mock.patch.object(core, "_log"), mock.patch("builtins.print"):
            self.assertEqual(core._cmd_start(), 0)
        restore.assert_not_called()
        proxy.assert_not_called()

    def test_windows_activation_refuses_unverified_native_session_before_pac(self):
        proxy = mock.Mock()
        proxy.start_direct_listener.return_value = (True, "OK", 49152)
        controller = mock.Mock()
        controller.session_verified.return_value = False
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(core, "runtime_dir", return_value=td), \
             mock.patch("windows_windivert_backend.compile_windivert_application_plan", return_value=("fixture",)), \
             mock.patch("windows_windivert_controller.WindowsWinDivertController", return_value=controller), \
             mock.patch.object(core, "enable_system_proxy") as enable:
            with self.assertRaisesRegex(RuntimeError, "not verified"):
                application_runtime._activate_windows_application_routing(proxy, {"local_http_port": 8080}, ("fixture",))
        controller.activate.assert_called_once()
        controller.session_verified.assert_called_once_with()
        controller.mark_lost.assert_called_once_with()
        controller.restore.assert_called_once_with()
        enable.assert_not_called()

    def test_windows_routing_loss_latches_once_without_reapply(self):
        stop = mock.Mock()
        stop.wait.side_effect = [False, False, False, True]
        proxy = mock.Mock(_stop=stop)
        controller = mock.Mock()
        controller.session_verified.side_effect = [True, False]
        with mock.patch.object(application_runtime.sys, "platform", "win32"), \
             mock.patch.object(application_runtime.time, "monotonic", return_value=0), \
             mock.patch.object(core, "structured_log") as log, \
             mock.patch.object(core, "reassert_missing_owned_pac") as repair:
            core._run_proxy_loop(proxy, controller)
        self.assertEqual(controller.session_verified.call_count, 2)
        controller.mark_lost.assert_called_once_with()
        controller.activate.assert_not_called()
        controller.restore.assert_not_called()
        proxy.stop.assert_not_called()
        repair.assert_not_called()
        self.assertEqual(log.call_args.kwargs["event"], "routing.windows.session_lost")

    def test_windows_existing_degraded_session_refuses_reenable(self):
        settings = dict(core.DEFAULT_SETTINGS, upstream=[{"host": "fixture.invalid"}])
        with mock.patch.object(core, "load_settings", return_value=settings), \
             mock.patch.object(core, "is_windows", return_value=True), \
             mock.patch.object(core, "is_running", return_value=True), \
             mock.patch("windows_windivert_controller.routing_session_health", return_value="degraded"), \
             mock.patch.object(core, "enable_system_proxy") as enable, \
             mock.patch.object(application_runtime, "_restore_windows_application_routing") as restore, \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_start(), 1)
        enable.assert_not_called()
        restore.assert_not_called()

    def test_windows_start_stops_new_engine_when_pid_persistence_fails(self):
        settings = dict(core.DEFAULT_SETTINGS, upstream=[{"host": "fixture.invalid"}])
        proxy = mock.Mock()
        proxy.start.return_value = (True, "OK")
        with mock.patch.object(core, "load_settings", return_value=settings), \
             mock.patch.object(core, "is_windows", return_value=True), \
             mock.patch.object(core, "is_running", return_value=False), \
             mock.patch.object(core, "proxy_listener_active", return_value=False), \
             mock.patch.object(core, "load_application_exclusions", return_value=()), \
             mock.patch.object(application_runtime, "_restore_windows_application_routing", return_value=True), \
             mock.patch.object(core, "ProxyCore", return_value=proxy), \
             mock.patch.object(core, "_write_pid", return_value=False), \
             mock.patch.object(core, "_remove_pid") as remove, \
             mock.patch.object(core, "enable_system_proxy") as enable, \
             mock.patch.object(application_runtime, "_activate_windows_application_routing") as activate, \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_start(), 1)
        proxy.stop.assert_called_once_with()
        remove.assert_called_once_with(application_runtime.os.getpid())
        enable.assert_not_called()
        activate.assert_not_called()

    def test_non_macos_proxy_loop_keeps_historical_wait_contract(self):
        stop_event = mock.Mock()
        stop_event.wait.side_effect = KeyboardInterrupt
        proxy = mock.Mock(_stop=stop_event)

        with mock.patch.object(application_runtime.sys, "platform", "linux"):
            with self.assertRaises(KeyboardInterrupt):
                core._run_proxy_loop(proxy)

        stop_event.wait.assert_called_once_with(3600)


    def test_macos_proxy_loop_refreshes_after_plain_wall_clock_gap(self):
        stop_event = mock.Mock()
        stop_event.wait.side_effect = [False, False, KeyboardInterrupt]
        proxy = mock.Mock(_stop=stop_event)

        with mock.patch.object(application_runtime.sys, "platform", "darwin"),              mock.patch.object(
                 application_runtime.time,
                 "time",
                 side_effect=[1000.0, 1045.0, 1047.0],
             ),              mock.patch.object(core, "refresh_system_proxy", return_value=True) as refresh,              mock.patch.object(core, "structured_log") as log:
            with self.assertRaises(KeyboardInterrupt):
                core._run_proxy_loop(proxy)

        self.assertEqual(
            stop_event.wait.call_args_list[:2],
            [
                mock.call(application_runtime.MACOS_RESUME_POLL_SECONDS),
                mock.call(application_runtime.MACOS_RESUME_SETTLE_SECONDS),
            ],
        )
        refresh.assert_called_once_with()
        self.assertEqual(
            [call.kwargs["phase"] for call in log.call_args_list],
            ["detected", "completed"],
        )
        self.assertEqual(
            log.call_args.kwargs["event"],
            "proxy.resume.wall_gap_refresh",
        )
        self.assertTrue(log.call_args.kwargs["refreshed"])

    def test_macos_proxy_loop_does_not_refresh_during_normal_awake_heartbeat(self):
        stop_event = mock.Mock()
        stop_event.wait.side_effect = [False, KeyboardInterrupt]
        proxy = mock.Mock(_stop=stop_event)

        with mock.patch.object(application_runtime.sys, "platform", "darwin"),              mock.patch.object(
                 application_runtime.time,
                 "time",
                 side_effect=[1000.0, 1001.1],
             ),              mock.patch.object(core, "refresh_system_proxy") as refresh,              mock.patch.object(core, "structured_log") as log:
            with self.assertRaises(KeyboardInterrupt):
                core._run_proxy_loop(proxy)

        refresh.assert_not_called()
        log.assert_not_called()

    def test_macos_proxy_loop_stop_during_settle_skips_refresh(self):
        stop_event = mock.Mock()
        stop_event.wait.side_effect = [False, True]
        proxy = mock.Mock(_stop=stop_event)

        with mock.patch.object(application_runtime.sys, "platform", "darwin"),              mock.patch.object(
                 application_runtime.time,
                 "time",
                 side_effect=[1000.0, 1045.0],
             ),              mock.patch.object(core, "refresh_system_proxy") as refresh,              mock.patch.object(core, "structured_log") as log:
            core._run_proxy_loop(proxy)

        refresh.assert_not_called()
        self.assertEqual(len(log.call_args_list), 1)
        self.assertEqual(log.call_args.kwargs["phase"], "detected")

    def test_stop_preflight_refusal_preserves_worker_and_network(self):
        with mock.patch.object(
                 core, "system_proxy_disable_preflight", return_value=False
             ) as preflight,              mock.patch.object(core, "_read_pid") as read_pid,              mock.patch.object(core, "_kill_pid") as kill,              mock.patch.object(core, "disable_system_proxy") as disable,              mock.patch("builtins.print"):
            self.assertEqual(core._cmd_stop(), 1)

        preflight.assert_called_once_with()
        read_pid.assert_not_called()
        kill.assert_not_called()
        disable.assert_not_called()

    def test_rollback_preflight_refusal_preserves_worker_and_network(self):
        with mock.patch.object(
                 core, "system_proxy_disable_preflight", return_value=False
             ) as preflight,              mock.patch.object(core, "_read_pid") as read_pid,              mock.patch.object(core, "_kill_pid") as kill,              mock.patch.object(core, "disable_system_proxy") as disable,              mock.patch("builtins.print"):
            self.assertEqual(core._cmd_rollback(), 1)

        preflight.assert_called_once_with()
        read_pid.assert_not_called()
        kill.assert_not_called()
        disable.assert_not_called()

    def test_stop_reports_incomplete_network_restore(self):
        with mock.patch.object(
                 core, "system_proxy_disable_preflight", return_value=True
             ),              mock.patch.object(core, "_read_pid", return_value=None), \
             mock.patch.object(core, "_kill_pid", return_value=False), \
             mock.patch.object(core, "is_running", return_value=False), \
             mock.patch.object(core, "_remove_pid") as remove_pid, \
             mock.patch.object(core, "disable_system_proxy", return_value=False), \
             mock.patch.object(core, "network_restore_pending", return_value=True), \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_stop(), 1)
        remove_pid.assert_called_once_with()

    def test_stop_refreshes_recovered_pid_before_kill(self):
        recovered = {"pid": 42, "created": None, "exe_path": "/owned"}
        with mock.patch.object(
                 core, "system_proxy_disable_preflight", return_value=True
             ),              mock.patch.object(
                 core, "_read_pid", side_effect=[None, recovered]
             ), \
             mock.patch.object(core, "_kill_pid", return_value=True) as kill, \
             mock.patch.object(core, "is_running", side_effect=[True, False, False]), \
             mock.patch.object(core, "_remove_pid"), \
             mock.patch.object(core, "disable_system_proxy", return_value=True), \
             mock.patch.object(core, "network_restore_pending", return_value=False), \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_stop(), 0)
        kill.assert_called_once_with(recovered)

    def test_rollback_reaches_network_restore_even_without_pid(self):
        with mock.patch.object(
                 core, "system_proxy_disable_preflight", return_value=True
             ),              mock.patch.object(core, "_read_pid", return_value=None), \
             mock.patch.object(core, "_kill_pid", return_value=False), \
             mock.patch.object(core, "is_running", return_value=False), \
             mock.patch.object(core, "_remove_pid") as remove_pid, \
             mock.patch.object(core, "disable_system_proxy", return_value=True) as disable, \
             mock.patch.object(core, "network_restore_pending", return_value=False), \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_rollback(), 0)
        remove_pid.assert_called_once_with()
        disable.assert_called_once_with()

    def test_rollback_refreshes_recovered_pid_before_kill(self):
        recovered = {"pid": 42, "created": None, "exe_path": "/owned"}
        with mock.patch.object(
                 core, "system_proxy_disable_preflight", return_value=True
             ),              mock.patch.object(
                 core, "_read_pid", side_effect=[None, recovered]
             ), \
             mock.patch.object(core, "_kill_pid", return_value=True) as kill, \
             mock.patch.object(core, "is_running", side_effect=[True, False, False]), \
             mock.patch.object(core, "_remove_pid"), \
             mock.patch.object(core, "disable_system_proxy", return_value=True), \
             mock.patch.object(core, "network_restore_pending", return_value=False), \
             mock.patch("builtins.print"):
            self.assertEqual(core._cmd_rollback(), 0)
        kill.assert_called_once_with(recovered)

    def test_status_uses_canonical_runtime_seams(self):
        settings = dict(core.DEFAULT_SETTINGS)
        outputs = []
        with mock.patch.object(core, "load_settings", return_value=settings), \
             mock.patch.object(core, "is_running", return_value=True), \
             mock.patch.object(core, "pac_url", return_value="http://127.0.0.1:8082/proxy.pac"), \
             mock.patch.object(core, "system_proxy_enabled", return_value=True), \
             mock.patch.object(core, "load_no_proxy", return_value=["one.test", "two.test"]), \
             mock.patch("builtins.print", side_effect=outputs.append):
            core._cmd_status()
        self.assertIn("RUNNING", outputs[0])
        self.assertEqual(outputs[1], "system proxy: ENABLED")
        self.assertEqual(outputs[2], "exceptions: 2 domains")


if __name__ == "__main__":
    unittest.main()