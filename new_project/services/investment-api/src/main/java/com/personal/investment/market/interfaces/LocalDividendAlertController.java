package com.personal.investment.market.interfaces;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.personal.investment.market.infrastructure.LocalAlertClient;
import org.springframework.context.annotation.Profile;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Local mock login resolves to the sole administrator on this Windows profile. */
@RestController
@Profile("local")
@RequestMapping("/api/v1/dividend-alerts")
public class LocalDividendAlertController {
  private final LocalAlertClient alerts;

  public LocalDividendAlertController(LocalAlertClient alerts) {
    this.alerts = alerts;
  }

  @GetMapping
  public ResponseEntity<JsonNode> status() {
    return response(alerts.request("status", JsonNodeFactory.instance.objectNode()));
  }

  @PostMapping(path = "/{action:save|remove|preview}", consumes = "application/json")
  public ResponseEntity<JsonNode> update(@PathVariable String action, @RequestBody JsonNode payload) {
    return response(alerts.request(action, payload));
  }

  private ResponseEntity<JsonNode> response(JsonNode body) {
    int status = body.path("ok").asBoolean() ? 200 : body.path("status").asInt(503);
    return ResponseEntity.status(status).cacheControl(CacheControl.noStore()).body(body);
  }
}
