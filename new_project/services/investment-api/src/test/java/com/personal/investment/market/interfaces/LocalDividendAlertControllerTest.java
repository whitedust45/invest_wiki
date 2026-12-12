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
import com.personal.investment.market.infrastructure.LocalAlertClient;
import java.nio.file.Path;
import java.time.Instant;
import java.util.Optional;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

class LocalDividendAlertControllerTest {
  @AfterEach
  void clearContext() {
    SecurityContextHolder.clearContext();
  }

  @Test
  void onlyAnAuthenticatedAdministratorCanManageRulesAndCannotSendNotifications(@TempDir Path home) throws Exception {
    var mapper = new ObjectMapper();
    var session = mock(RedisSessionStore.class);
    when(session.find("test")).thenReturn(Optional.of(new RedisSessionStore.StoredSession(
        "local", Role.ADMIN, 1L, Instant.now().plusSeconds(60))));
    var client = new LocalAlertClient(mapper, Path.of("../../.."), "", home.toString());
    var mvc = MockMvcBuilders.standaloneSetup(new LocalDividendAlertController(client))
        .addFilters(new SessionAuthenticationFilter(session, mapper)).build();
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
