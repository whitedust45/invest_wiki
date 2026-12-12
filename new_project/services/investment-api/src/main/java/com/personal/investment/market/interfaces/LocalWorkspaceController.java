package com.personal.investment.market.interfaces;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.personal.investment.market.infrastructure.LocalWorkspaceClient;
import org.springframework.context.annotation.Profile;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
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
      @RequestParam(defaultValue = "") String kind, @RequestParam(defaultValue = "") String id) {
    var query = JsonNodeFactory.instance.objectNode().put("q", q).put("kind", kind).put("id", id);
    return response(workspace.request("wiki", query));
  }

  @GetMapping("/dividend-alerts")
  public ResponseEntity<JsonNode> status() {
    return response(workspace.request("status", JsonNodeFactory.instance.objectNode()));
  }

  @PostMapping(path = "/dividend-alerts/{action:save|remove|preview}", consumes = "application/json")
  public ResponseEntity<JsonNode> update(@PathVariable String action, @RequestBody JsonNode payload) {
    return response(workspace.request(action, payload));
  }

  private ResponseEntity<JsonNode> response(JsonNode body) {
    int status = body.path("ok").asBoolean() ? 200 : body.path("status").asInt(503);
    return ResponseEntity.status(status).cacheControl(CacheControl.noStore()).body(body);
  }
}
