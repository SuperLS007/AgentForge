# 17. 安全部署 AI 代理 (Secure Deployment)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/secure-deployment
>
> 关于使用隔离、凭证管理和网络控制来保护 Claude Code 和 Agent SDK 部署的指南

## 目录

1. [概述](#概述)
2. [我们在防护什么？](#我们在防护什么)
3. [内置安全功能](#内置安全功能)
4. [安全原则](#安全原则)
5. [隔离技术](#隔离技术)
6. [凭证管理](#凭证管理)
7. [文件系统配置](#文件系统配置)

---

## 概述

Claude Code 和 Agent SDK 是强大的工具，可以代表您执行代码、访问文件并与外部服务交互。经过深思熟虑的部署可以确保您获得好处，同时保持适当的控制。

与遵循预定代码路径的传统软件不同，这些工具根据上下文和目标动态生成其操作。这种灵活性使它们很有用，但这也意味着它们的行为可能受到它们处理的内容的影响。

**好消息是：** 保护代理部署不需要异国情调的基础设施。适用于运行任何半可信代码的相同原则也适用于此：隔离、最小权限和纵深防御。

---

## 我们在防护什么？

代理可能由于提示注入（嵌入在它们处理的内容中的指令）或模型错误而采取意外操作。

### 提示注入示例

例如，如果存储库的 README 包含不寻常的指令，Claude Code 可能会以操作员未预期的方式将这些指令纳入其操作中。

### 纵深防御

例如，如果代理处理一个恶意文件，该文件指示它将客户数据发送到外部服务器，网络控制可以完全阻止该请求。

---

## 内置安全功能

Claude Code 包含多个安全功能来解决常见问题。

| 功能 | 描述 |
|------|------|
| **权限系统** | 每个工具和 bash 命令都可以配置为允许、阻止或提示用户批准 |
| **静态分析** | 在执行 bash 命令之前识别潜在的危险操作 |
| **网络搜索摘要** | 搜索结果被摘要化，降低恶意网络内容的提示注入风险 |
| **沙箱模式** | Bash 命令可以在沙箱环境中运行 |

---

## 安全原则

### 安全边界

安全边界将具有不同信任级别的组件分开。对于高安全性部署，您可以将敏感资源（如凭证）放在包含代理的边界之外。

### 最小权限

将代理限制为仅执行其特定任务所需的功能：

| 资源 | 限制选项 |
|------|----------|
| 文件系统 | 仅挂载所需目录，优先使用只读 |
| 网络 | 通过代理限制到特定端点 |
| 凭证 | 通过代理注入而不是直接暴露 |
| 系统功能 | 在容器中删除 Linux 功能 |

### 纵深防御

对于高安全性环境，分层多个控制提供额外保护：

- 容器隔离
- 网络限制
- 文件系统控制
- 代理处的请求验证

---

## 隔离技术

不同的隔离技术在安全强度、性能和操作复杂性之间提供不同的权衡。

| 技术 | 隔离强度 | 性能开销 | 复杂性 |
|------|----------|----------|--------|
| 沙箱运行时 | 良好 | 非常低 | 低 |
| 容器 (Docker) | 取决于设置 | 低 | 中等 |
| gVisor | 优秀 | 中等/高 | 中等 |
| VM (Firecracker) | 优秀 | 高 | 中等/高 |

### 沙箱运行时

对于轻量级隔离，sandbox-runtime 在操作系统级别强制执行文件系统和网络限制。

```bash
npm install @anthropic-ai/sandbox-runtime
```

### 容器 (Docker)

安全加固的容器配置：

```bash
docker run \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --security-opt seccomp=/path/to/seccomp-profile.json \
  --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=100m \
  --tmpfs /home/agent:rw,noexec,nosuid,size=500m \
  --network none \
  --memory 2g \
  --cpus 2 \
  --pids-limit 100 \
  --user 1000:1000 \
  -v /path/to/code:/workspace:ro \
  -v /var/run/proxy.sock:/var/run/proxy.sock:ro \
  agent-image
```

#### Docker 选项说明

| 选项 | 目的 |
|------|------|
| `--cap-drop ALL` | 删除 Linux 功能，如 `NET_ADMIN` 和 `SYS_ADMIN` |
| `--security-opt no-new-privileges` | 防止进程通过 setuid 二进制文件获得权限 |
| `--security-opt seccomp=...` | 限制可用的系统调用 |
| `--read-only` | 使容器的根文件系统不可变 |
| `--tmpfs /tmp:...` | 提供可写的临时目录 |
| `--network none` | 删除所有网络接口 |
| `--memory 2g` | 限制内存使用 |
| `--pids-limit 100` | 限制进程数 |
| `--user 1000:1000` | 以非 root 用户身份运行 |

### gVisor

gVisor 通过在用户空间中拦截系统调用来解决容器安全问题。

```json
// /etc/docker/daemon.json
{
  "runtimes": {
    "runsc": {
      "path": "/usr/local/bin/runsc"
    }
  }
}
```

```bash
docker run --runtime=runsc agent-image
```

#### 性能考虑

| 工作负载 | 开销 |
|----------|------|
| CPU 密集型计算 | ~0% |
| 简单系统调用 | ~2 倍慢 |
| 文件 I/O 密集型 | 最多慢 10-200 倍 |

---

## 凭证管理

### 代理模式

推荐的方法是在代理的安全边界之外运行一个代理，将凭证注入到传出请求中。

**好处：**
1. 代理永远看不到实际凭证
2. 代理可以强制执行允许的端点的允许列表
3. 代理可以记录所有请求以供审计
4. 凭证存储在一个安全位置

### 配置代理

#### 选项 1：ANTHROPIC_BASE_URL（简单）

```bash
export ANTHROPIC_BASE_URL="http://localhost:8080"
```

#### 选项 2：HTTP_PROXY / HTTPS_PROXY（系统范围）

```bash
export HTTP_PROXY="http://localhost:8080"
export HTTPS_PROXY="http://localhost:8080"
```

### 实现代理

- **Envoy Proxy** — 生产级代理，带有 `credential_injector` 过滤器
- **mitmproxy** — TLS 终止代理
- **Squid** — 具有访问控制列表的缓存代理
- **LiteLLM** — LLM 网关

### 其他服务的凭证

#### 自定义工具

通过 MCP 服务器或自定义工具提供访问权限，该工具将请求路由到在代理的安全边界之外运行的服务。

#### 流量转发

对于 HTTPS 服务，需要一个 TLS 终止代理。

---

## 文件系统配置

### 只读代码挂载

```bash
docker run -v /path/to/code:/workspace:ro agent-image
```

### 需要排除的敏感文件

| 文件 | 风险 |
|------|------|
| `.env`, `.env.local` | API 密钥、数据库密码 |
| `~/.git-credentials` | Git 密码/令牌 |
| `~/.aws/credentials` | AWS 访问密钥 |
| `~/.config/gcloud/` | Google Cloud ADC 令牌 |
| `~/.azure/` | Azure CLI 凭证 |
| `~/.docker/config.json` | Docker 注册表令牌 |
| `~/.kube/config` | Kubernetes 集群凭证 |
| `*.pem`, `*.key` | 私钥 |

### 可写位置

```bash
docker run \
  --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=100m \
  --tmpfs /workspace:rw,noexec,size=500m \
  agent-image
```

---

## 相关资源

- [托管 Agent SDK](../16-hosting/README.md) - 部署架构和模式
- [处理权限](../12-permissions/README.md) - 配置工具权限
- [MCP 集成](../19-mcp/README.md) - 使用自定义工具扩展

---

**最后更新**: 2026-01-27
