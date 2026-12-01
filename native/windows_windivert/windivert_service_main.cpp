#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <sddl.h>

#include <array>
#include <cstdint>
#include <string>
#include <vector>

#include "windivert_service_protocol.h"
#include "windivert_routing_session.h"

#pragma comment(lib, "Advapi32.lib")

namespace {
constexpr wchar_t kServiceName[] = L"ArvectumProxyWinDivertRouting";
constexpr wchar_t kPipeName[] = L"\\\\.\\pipe\\Arvectum.ProxyLauncher.WinDivertRouting";
constexpr DWORD kMaxFrameBytes = 1024 * 1024;
constexpr DWORD kClientIoTimeoutMs = 5000;

SERVICE_STATUS_HANDLE g_status_handle = nullptr;
HANDLE g_stop_event = nullptr;

void ReportStatus(DWORD state, DWORD error = NO_ERROR) {
    SERVICE_STATUS status{};
    status.dwServiceType = SERVICE_WIN32_OWN_PROCESS;
    status.dwCurrentState = state;
    status.dwWin32ExitCode = error;
    status.dwControlsAccepted =
        state == SERVICE_RUNNING ? SERVICE_ACCEPT_STOP : 0;
    SetServiceStatus(g_status_handle, &status);
}

DWORD WINAPI ControlHandler(DWORD control, DWORD, LPVOID, LPVOID) {
    if (control == SERVICE_CONTROL_STOP && g_stop_event != nullptr) {
        ReportStatus(SERVICE_STOP_PENDING);
        SetEvent(g_stop_event);
        return NO_ERROR;
    }
    return ERROR_CALL_NOT_IMPLEMENTED;
}

bool IoExact(
    HANDLE pipe,
    void* buffer,
    DWORD bytes,
    bool write) noexcept
{
    auto* cursor = static_cast<unsigned char*>(buffer);
    DWORD total = 0;
    while (total < bytes) {
        HANDLE event = CreateEventW(nullptr, TRUE, FALSE, nullptr);
        if (event == nullptr) {
            return false;
        }
        OVERLAPPED overlapped{};
        overlapped.hEvent = event;
        DWORD transferred = 0;
        BOOL started = write
            ? WriteFile(
                pipe, cursor + total, bytes - total,
                &transferred, &overlapped)
            : ReadFile(
                pipe, cursor + total, bytes - total,
                &transferred, &overlapped);
        if (!started && GetLastError() == ERROR_IO_PENDING) {
            HANDLE waits[2] = {g_stop_event, event};
            const DWORD wait = WaitForMultipleObjects(
                2, waits, FALSE, kClientIoTimeoutMs);
            if (wait == WAIT_OBJECT_0 + 1) {
                started = GetOverlappedResult(
                    pipe, &overlapped, &transferred, FALSE);
            } else {
                CancelIoEx(pipe, &overlapped);
                CloseHandle(event);
                return false;
            }
        }
        if (!started || transferred == 0) {
            CloseHandle(event);
            return false;
        }
        total += transferred;
        CloseHandle(event);
    }
    return true;
}

bool ReadExact(HANDLE pipe, void* buffer, DWORD bytes) noexcept {
    return IoExact(pipe, buffer, bytes, false);
}

bool WriteExact(
    HANDLE pipe,
    const void* buffer,
    DWORD bytes) noexcept
{
    return IoExact(
        pipe,
        const_cast<void*>(buffer),
        bytes,
        true);
}

bool WriteFrame(HANDLE pipe, const std::string& response) noexcept {
    if (response.empty() || response.size() > kMaxFrameBytes) {
        return false;
    }
    const std::uint32_t length =
        static_cast<std::uint32_t>(response.size());
    std::array<unsigned char, 4> header{
        static_cast<unsigned char>(length & 0xff),
        static_cast<unsigned char>((length >> 8) & 0xff),
        static_cast<unsigned char>((length >> 16) & 0xff),
        static_cast<unsigned char>((length >> 24) & 0xff),
    };
    return WriteExact(
        pipe, header.data(), static_cast<DWORD>(header.size())) &&
        WriteExact(
            pipe, response.data(), static_cast<DWORD>(response.size()));
}

bool QueryPipeClientSid(
    HANDLE pipe,
    std::vector<unsigned char>* storage,
    PSID* sid,
    std::string* error) noexcept
{
    if (storage == nullptr || sid == nullptr) {
        return false;
    }
    *sid = nullptr;
    if (!ImpersonateNamedPipeClient(pipe)) {
        if (error != nullptr) {
            *error = "named-pipe client impersonation failed";
        }
        return false;
    }
    HANDLE token = nullptr;
    bool ok = false;
    if (OpenThreadToken(GetCurrentThread(), TOKEN_QUERY, TRUE, &token)) {
        DWORD required = 0;
        GetTokenInformation(token, TokenUser, nullptr, 0, &required);
        if (required != 0 && GetLastError() == ERROR_INSUFFICIENT_BUFFER) {
            storage->resize(required);
            if (GetTokenInformation(
                    token, TokenUser, storage->data(), required, &required)) {
                TOKEN_USER* user =
                    reinterpret_cast<TOKEN_USER*>(storage->data());
                if (IsValidSid(user->User.Sid)) {
                    *sid = user->User.Sid;
                    ok = true;
                }
            }
        }
        CloseHandle(token);
    }
    RevertToSelf();
    if (!ok && error != nullptr) {
        *error = "named-pipe client SID query failed";
    }
    return ok;
}

void HandleClient(
    HANDLE pipe,
    arvectum::windivert::RoutingSession* lifecycle)
{
    std::array<unsigned char, 4> header{};
    if (!ReadExact(
            pipe, header.data(), static_cast<DWORD>(header.size()))) {
        return;
    }
    const std::uint32_t length =
        static_cast<std::uint32_t>(header[0]) |
        (static_cast<std::uint32_t>(header[1]) << 8) |
        (static_cast<std::uint32_t>(header[2]) << 16) |
        (static_cast<std::uint32_t>(header[3]) << 24);
    if (length == 0 || length > kMaxFrameBytes) {
        return;
    }
    std::vector<unsigned char> body(length);
    if (!ReadExact(pipe, body.data(), length)) {
        return;
    }

    arvectum::windivert::ServiceRequest request{};
    std::string error;
    if (!arvectum::windivert::ParseServiceRequest(
            body.data(), body.size(), &request, &error)) {
        WriteFrame(
            pipe,
            "{\"command\":\"invalid\","
            "\"error\":\"invalid request\","
            "\"protocol_version\":1,"
            "\"status\":\"error\"}");
        return;
    }

    std::vector<unsigned char> sid_storage;
    PSID caller_sid = nullptr;
    if (!QueryPipeClientSid(pipe, &sid_storage, &caller_sid, &error)) {
        const std::string response =
            arvectum::windivert::BuildServiceResponse(
                request, false, error.c_str(), false, false);
        WriteFrame(pipe, response);
        return;
    }

    bool ok = false;
    bool resources_verified = false;
    const bool restore =
        request.command == arvectum::windivert::ServiceCommand::kRestore;
    if (restore) {
        ok = lifecycle->RestoreForCaller(
            request, caller_sid, &resources_verified, &error);
    } else if (request.command == arvectum::windivert::ServiceCommand::kStatus) {
        ok = lifecycle->StatusForCaller(request, caller_sid, &error);
    } else {
        ok = lifecycle->Apply(request, caller_sid, &error);
    }
    const std::string response =
        arvectum::windivert::BuildServiceResponse(
            request,
            ok,
            error.empty() ? nullptr : error.c_str(),
            restore,
            resources_verified);
    WriteFrame(pipe, response);
}

SECURITY_ATTRIBUTES PipeSecurity(PSECURITY_DESCRIPTOR* descriptor) {
    SECURITY_ATTRIBUTES attributes{};
    attributes.nLength = sizeof(attributes);
    constexpr wchar_t kSddl[] =
        L"D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GRGW;;;IU)";
    if (ConvertStringSecurityDescriptorToSecurityDescriptorW(
            kSddl, SDDL_REVISION_1, descriptor, nullptr)) {
        attributes.lpSecurityDescriptor = *descriptor;
    }
    return attributes;
}

enum class ConnectionWaitResult {
    kConnected,
    kStop,
    kProxyExited,
    kFailed,
};

ConnectionWaitResult WaitForConnection(
    HANDLE pipe,
    HANDLE proxy_process) noexcept
{
    HANDLE event = CreateEventW(nullptr, TRUE, FALSE, nullptr);
    if (event == nullptr) {
        return ConnectionWaitResult::kFailed;
    }
    OVERLAPPED overlapped{};
    overlapped.hEvent = event;
    BOOL connected = ConnectNamedPipe(pipe, &overlapped);
    ConnectionWaitResult result = ConnectionWaitResult::kFailed;
    if (connected || GetLastError() == ERROR_PIPE_CONNECTED) {
        result = ConnectionWaitResult::kConnected;
    } else if (GetLastError() == ERROR_IO_PENDING) {
        HANDLE waits[3] = {g_stop_event, event, proxy_process};
        const DWORD count = proxy_process != nullptr ? 3 : 2;
        const DWORD wait = WaitForMultipleObjects(
            count, waits, FALSE, INFINITE);
        if (wait == WAIT_OBJECT_0 + 1) {
            DWORD transferred = 0;
            result = GetOverlappedResult(
                pipe, &overlapped, &transferred, FALSE)
                ? ConnectionWaitResult::kConnected
                : ConnectionWaitResult::kFailed;
        } else {
            CancelIoEx(pipe, &overlapped);
            result = wait == WAIT_OBJECT_0
                ? ConnectionWaitResult::kStop
                : (wait == WAIT_OBJECT_0 + 2
                    ? ConnectionWaitResult::kProxyExited
                    : ConnectionWaitResult::kFailed);
        }
    }
    CloseHandle(event);
    return result;
}

void RunPipeLoop(arvectum::windivert::RoutingSession* lifecycle) {
    while (WaitForSingleObject(g_stop_event, 0) == WAIT_TIMEOUT) {
        PSECURITY_DESCRIPTOR descriptor = nullptr;
        SECURITY_ATTRIBUTES attributes = PipeSecurity(&descriptor);
        HANDLE pipe = CreateNamedPipeW(
            kPipeName,
            PIPE_ACCESS_DUPLEX | FILE_FLAG_OVERLAPPED,
            PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT |
                PIPE_REJECT_REMOTE_CLIENTS,
            1,
            kMaxFrameBytes,
            kMaxFrameBytes,
            1000,
            attributes.lpSecurityDescriptor ? &attributes : nullptr);
        if (descriptor != nullptr) {
            LocalFree(descriptor);
        }
        if (pipe == INVALID_HANDLE_VALUE) {
            if (WaitForSingleObject(g_stop_event, 250) != WAIT_TIMEOUT) {
                break;
            }
            continue;
        }
        const ConnectionWaitResult wait = WaitForConnection(
            pipe, lifecycle->ProxyProcessHandle());
        if (wait == ConnectionWaitResult::kConnected) {
            HandleClient(pipe, lifecycle);
            FlushFileBuffers(pipe);
            DisconnectNamedPipe(pipe);
        } else if (wait == ConnectionWaitResult::kProxyExited) {
            bool verified = false;
            std::string ignored;
            lifecycle->Restore(&verified, &ignored);
        }
        CloseHandle(pipe);
        if (wait == ConnectionWaitResult::kStop) {
            break;
        }
    }
}

void WINAPI ServiceMain(DWORD, wchar_t**) {
    g_status_handle = RegisterServiceCtrlHandlerExW(
        kServiceName, ControlHandler, nullptr);
    if (g_status_handle == nullptr) {
        return;
    }
    g_stop_event = CreateEventW(nullptr, TRUE, FALSE, nullptr);
    if (g_stop_event == nullptr) {
        ReportStatus(SERVICE_STOPPED, GetLastError());
        return;
    }

    arvectum::windivert::RoutingSession lifecycle;
    ReportStatus(SERVICE_RUNNING);
    RunPipeLoop(&lifecycle);
    bool verified = false;
    std::string ignored;
    lifecycle.Restore(&verified, &ignored);

    CloseHandle(g_stop_event);
    g_stop_event = nullptr;
    ReportStatus(SERVICE_STOPPED);
}
}  // namespace

int wmain() {
    SERVICE_TABLE_ENTRYW table[] = {
        {const_cast<LPWSTR>(kServiceName), ServiceMain},
        {nullptr, nullptr},
    };
    if (!StartServiceCtrlDispatcherW(table)) {
        return static_cast<int>(GetLastError());
    }
    return 0;
}
