package com.personal.investment.market.interfaces;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.personal.investment.market.infrastructure.LocalWorkspaceClient;
import java.util.UUID;
import org.slf4j.MDC;
import org.springframework.context.annotation.Profile;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Local mock login resolves to the sole administrator on this Windows profile. */
@RestController
@Profile("local")
@RequestMapping("/api/v1")
public class LocalWorkspaceController {
  private final LocalWorkspaceClient workspace;

  public LocalWorkspaceController(LocalWorkspaceClient workspace) {
    this.workspace = workspace;
  }

  @GetMapping("/wiki")
  public ResponseEntity<JsonNode> wiki(@RequestParam(defaultValue = "") String q,
      @RequestParam(defaultValue = "") String kind, @RequestParam(defaultValue = "") String id,
      @RequestParam(defaultValue = "0") String drafts, @RequestParam(defaultValue = "") String cursor,
      @RequestParam(defaultValue = "20") String limit) {
    var query = JsonNodeFactory.instance.objectNode().put("q", q).put("kind", kind).put("id", id)
        .put("drafts", drafts).put("cursor", cursor).put("limit", limit);
    return response(workspace.request("wiki", query));
  }

  @GetMapping("/dividend-alerts")
  public ResponseEntity<JsonNode> status(@RequestParam(defaultValue = "") String cursor,
      @RequestParam(defaultValue = "30") String limit) {
    return response(workspace.request("status", JsonNodeFactory.instance.objectNode()
        .put("cursor", cursor).put("limit", limit)));
  }

  @PostMapping(path = "/dividend-alerts/{action:save|remove|preview}", consumes = "application/json")
  public ResponseEntity<JsonNode> update(@PathVariable String action, @RequestBody JsonNode payload,
      @RequestHeader(value = "Idempotency-Key", required = false) String key) {
    if (payload instanceof ObjectNode input) {
      // Store the receipt with the rule in the same SQLite transaction, including on the web client.
      input.put("_requestId", key);
    }
    return response(workspace.request(action, payload));
  }

  private ResponseEntity<JsonNode> response(JsonNode body) {
    int status = body.path("ok").asBoolean() ? 200 : body.path("status").asInt(503);
    if (status >= 400 && body instanceof ObjectNode error) {
      String traceId = MDC.get("traceId");
      error.put("traceId", traceId == null ? UUID.randomUUID().toString() : traceId);
      error.put("code", switch (status) {
        case 400 -> "INVALID_WORKSPACE_REQUEST";
        case 404 -> "WIKI_PAGE_NOT_FOUND";
        case 409 -> "ALERT_RULE_CONFLICT";
        default -> "LOCAL_WORKSPACE_UNAVAILABLE";
      });
      error.putArray("details");
    }
    return ResponseEntity.status(status).cacheControl(CacheControl.noStore()).body(body);
  }
}
