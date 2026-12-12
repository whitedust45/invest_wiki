package com.personal.investment.market.infrastructure;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.FutureTask;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

/** Optional local-only extension. No listening port, user paths, tokens or ledger data in the RPC. */
@Component
@Profile("local")
public class LocalAlertClient {
  private static final int MAX_INPUT = 16 * 1024;
  private static final int MAX_OUTPUT = 4 * 1024 * 1024;
  private static final Set<String> ACTIONS = Set.of("status", "save", "remove", "preview");
  private final ObjectMapper mapper;
  private final Path root;
  private final String python;
  private final String home;
  private final Semaphore slots = new Semaphore(3);

  public LocalAlertClient(ObjectMapper mapper, @Value("${INVEST_WORKSPACE:../../..}") Path root,
      @Value("${INVEST_PYTHON:}") String python, @Value("${INVEST_ALERT_HOME:}") String home) {
    this.mapper = mapper;
    this.root = root.toAbsolutePath().normalize();
    this.python = python.isBlank() ? (System.getProperty("os.name").startsWith("Windows") ? "python" : "python3") : python;
    this.home = home;
  }

  public JsonNode request(String action, JsonNode payload) {
    if (!ACTIONS.contains(action)) {
      return error(400, "不支持的监控操作");
    }
    if (!Files.isRegularFile(root.resolve("modules/dividend_alerts/cli.py"))) {
      return error(503, "本机监控组件未就绪，请检查工作目录");
    }
    if (!slots.tryAcquire()) {
      return error(503, "监控正在读取数据，请稍后再试");
    }
    Process process = null;
    try {
      byte[] input = mapper.writeValueAsBytes(payload);
      if (input.length > MAX_INPUT) {
        return error(400, "规则内容过长");
      }
      var command = new ProcessBuilder(python, "-B", "-X", "utf8", "-m", "modules.dividend_alerts.cli",
          "rpc", action).directory(root.toFile()).redirectError(ProcessBuilder.Redirect.DISCARD);
      if (!home.isBlank()) {
        command.environment().put("INVEST_ALERT_HOME", home);
      }
      process = command.start();
      try (var stdin = process.getOutputStream()) {
        stdin.write(input);
      }
      try (var stdout = process.getInputStream()) {
        var reader = new FutureTask<>(() -> stdout.readNBytes(MAX_OUTPUT + 1));
        Thread.startVirtualThread(reader);
        if (!process.waitFor("preview".equals(action) ? 50 : 8, TimeUnit.SECONDS)) {
          process.destroyForcibly();
          return error(503, "本机监控读取超时，请稍后重试");
        }
        byte[] output = reader.get(2, TimeUnit.SECONDS);
        if (output.length <= MAX_OUTPUT && process.exitValue() == 0) {
          var result = mapper.readTree(output);
          if (result != null && result.path("ok").isBoolean()) {
            return result;
          }
        }
      }
    } catch (IOException | ExecutionException | TimeoutException exception) {
      return error(503, "本机监控未就绪，请检查 Python 和工作目录");
    } catch (InterruptedException interrupted) {
      Thread.currentThread().interrupt();
    } finally {
      if (process != null && process.isAlive()) {
        process.destroyForcibly();
      }
      slots.release();
    }
    return error(503, "本机监控响应异常");
  }

  private JsonNode error(int status, String message) {
    return mapper.createObjectNode().put("ok", false).put("status", status).put("message", message);
  }
}
