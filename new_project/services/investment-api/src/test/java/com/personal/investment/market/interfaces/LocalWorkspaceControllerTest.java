package com.personal.investment.market.interfaces;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.personal.investment.bootstrap.config.SessionAuthenticationFilter;
import com.personal.investment.identity.domain.Role;
import com.personal.investment.identity.infrastructure.RedisSessionStore;
import com.personal.investment.market.infrastructure.LocalWorkspaceClient;
import java.nio.file.Path;
import java.time.Instant;
import java.util.Optional;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

class LocalWorkspaceControllerTest {
  @AfterEach
  void clearContext() {
    SecurityContextHolder.clearContext();
  }

  private org.springframework.test.web.servlet.MockMvc localClient(Path home) {
    var mapper = new ObjectMapper();
    var session = mock(RedisSessionStore.class);
    when(session.find("test")).thenReturn(Optional.of(new RedisSessionStore.StoredSession(
        "local", Role.ADMIN, 1L, Instant.now().plusSeconds(60))));
    var client = new LocalWorkspaceClient(mapper, Path.of("../../.."), "", home.toString());
    return MockMvcBuilders.standaloneSetup(new LocalWorkspaceController(client))
        .addFilters(new SessionAuthenticationFilter(session, mapper)).build();
  }

  @Test
  void wikiAllowsAuthenticatedReadsOnly(@TempDir Path home) throws Exception {
    var mvc = localClient(home);
    var wiki = "/api/v1/wiki";
    mvc.perform(get(wiki)).andExpect(status().isUnauthorized());
    mvc.perform(get(wiki).header("Authorization", "Bearer test").param("q", "600036").param("kind", "entity"))
        .andExpect(status().isOk()).andExpect(jsonPath("$.items[0].id").value("china-merchants-bank"))
        .andExpect(jsonPath("$.items[0].body").doesNotExist());
    mvc.perform(get(wiki).header("Authorization", "Bearer test").param("id", "moat"))
        .andExpect(status().isOk()).andExpect(jsonPath("$.page.sources").isNotEmpty());
    mvc.perform(get(wiki).header("Authorization", "Bearer test").param("id", "../raw/notes"))
        .andExpect(status().isBadRequest());
    var draft = "qld-qqq-120ma-tactical-strategy";
    mvc.perform(get(wiki).header("Authorization", "Bearer test").param("id", draft))
        .andExpect(status().isNotFound());
    mvc.perform(get(wiki).header("Authorization", "Bearer test").param("id", draft).param("drafts", "1"))
        .andExpect(status().isOk()).andExpect(jsonPath("$.page.status").value("draft"))
        .andExpect(jsonPath("$.page.sources[?(@.provider == 'Yahoo Finance')].metric").isNotEmpty());
    mvc.perform(get(wiki).header("Authorization", "Bearer test").param("limit", "1"))
        .andExpect(status().isOk()).andExpect(jsonPath("$.items.length()").value(1))
        .andExpect(jsonPath("$.nextCursor").isNotEmpty());
    mvc.perform(post(wiki).header("Authorization", "Bearer test"))
        .andExpect(status().isMethodNotAllowed());
  }

  @Test
  void replaysConfirmedWritesAndReturnsTraceableFailures(@TempDir Path home) throws Exception {
    var mvc = localClient(home);
    var path = "/api/v1/dividend-alerts";
    var rule = """
        {"symbol":"600036","limits":{"pe":{"low":"8"}}}
        """;
    for (int i = 0; i < 2; i++) {
      mvc.perform(post(path + "/save").header("Authorization", "Bearer test")
          .header("Idempotency-Key", "local-1").contentType("application/json").content(rule))
          .andExpect(status().isOk()).andExpect(jsonPath("$.rules.length()").value(1));
    }
    mvc.perform(post(path + "/save").header("Authorization", "Bearer test")
        .header("Idempotency-Key", "local-1").contentType("application/json").content(rule.replace("8", "9")))
        .andExpect(status().isConflict()).andExpect(jsonPath("$.code").isNotEmpty())
        .andExpect(jsonPath("$.details").isArray()).andExpect(jsonPath("$.traceId").isNotEmpty());
    mvc.perform(get(path).header("Authorization", "Bearer test").param("limit", "0"))
        .andExpect(status().isBadRequest()).andExpect(jsonPath("$.traceId").isNotEmpty());
  }

  @Test
  void onlyAnAuthenticatedAdministratorCanManageRulesAndCannotSendNotifications(@TempDir Path home) throws Exception {
    var mvc = localClient(home);
    var path = "/api/v1/dividend-alerts";
    var rule = """
        {"symbol":"000001","name":"测试","limits":{"priceCent":{"low":"1200"}}}
        """;
    mvc.perform(get(path)).andExpect(status().isUnauthorized());
    mvc.perform(post(path + "/run").header("Authorization", "Bearer test")
        .contentType("application/json").content("{}")).andExpect(status().isNotFound());
    mvc.perform(post(path + "/save").header("Authorization", "Bearer test")
        .contentType("application/json").content(rule)).andExpect(status().isOk())
        .andExpect(jsonPath("$.rules[0].limits.priceCent.low").value("1200"));
    mvc.perform(get(path).header("Authorization", "Bearer test")).andExpect(status().isOk())
        .andExpect(jsonPath("$.rules[0].name").value("测试"))
        .andExpect(jsonPath("$.history").isEmpty());
    mvc.perform(post(path + "/save").header("Authorization", "Bearer test")
        .contentType("application/json").content(rule)).andExpect(status().isConflict());
    mvc.perform(post(path + "/save").header("Authorization", "Bearer test")
        .contentType("application/json").content(rule.replace("\"1200\"", "1200")))
        .andExpect(status().isBadRequest());
  }
}
