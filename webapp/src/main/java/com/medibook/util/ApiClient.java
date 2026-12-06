package com.medibook.util;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/**
 * Minimal HttpClient wrapper. (Member 6 provides the shared version;
 * keep the same method names so you can swap it in.)
 * Throws IOException when the service is down / times out.
 */
public final class ApiClient {
    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();

    public static final String UNAVAILABLE_MSG =
            "This service is temporarily unavailable, please try again";

    private ApiClient() {}

    public static class Result {
        public final int status;
        public final String body;
        Result(int status, String body) { this.status = status; this.body = body; }

        public boolean isOk() { return status >= 200 && status < 300; }

        public JsonObject json() {
            try {
                return JsonParser.parseString(body).getAsJsonObject();
            } catch (Exception e) {
                return new JsonObject();
            }
        }

        /** Message from {"error": {"code": ..., "message": ...}} or a fallback. */
        public String errorMessage() {
            try {
                return json().getAsJsonObject("error").get("message").getAsString();
            } catch (Exception e) {
                return "Unexpected response from the service (HTTP " + status + ")";
            }
        }

        public String errorCode() {
            try {
                return json().getAsJsonObject("error").get("code").getAsString();
            } catch (Exception e) {
                return "";
            }
        }
    }

    public static Result postJson(String url, JsonObject body) throws IOException {
        HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(5))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(body.toString()))
                .build();
        return send(req);
    }

    public static Result get(String url) throws IOException {
        HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(5))
                .GET().build();
        return send(req);
    }

    public static Result putJson(String url, JsonObject body) throws IOException {
        HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(5))
                .header("Content-Type", "application/json")
                .PUT(HttpRequest.BodyPublishers.ofString(body.toString()))
                .build();
        return send(req);
    }

    public static Result put(String url) throws IOException {
        HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(5))
                .PUT(HttpRequest.BodyPublishers.noBody())
                .build();
        return send(req);
    }

    private static Result send(HttpRequest req) throws IOException {
        try {
            HttpResponse<String> res = CLIENT.send(req, HttpResponse.BodyHandlers.ofString());
            return new Result(res.statusCode(), res.body());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IOException(e);
        }
    }
}
