package com.medibook.servlet;

import com.google.gson.*;
import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.*;

@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {
    private static final List<String> SPECIALTIES =
            List.of("Cardiology", "ENT", "Dermatology", "Pediatrics", "Dentistry");

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        String specialty = req.getParameter("specialty") == null ? "" : req.getParameter("specialty").trim();

        String url = AppConfig.get("service.doctor.url") + "/api/doctors";
        if (!specialty.isEmpty()) {
            url += "?specialty=" + URLEncoder.encode(specialty, StandardCharsets.UTF_8);
        }

        List<Map<String, String>> doctors = new ArrayList<>();
        String error = null;
        try {
            ApiClient.Result r = ApiClient.get(url);
            if (r.status == 200) {
                for (JsonElement el : JsonParser.parseString(r.body).getAsJsonArray()) {
                    JsonObject d = el.getAsJsonObject();
                    Map<String, String> m = new LinkedHashMap<>();
                    m.put("doctor_id", d.get("doctor_id").getAsString());
                    m.put("name", d.get("name").getAsString());
                    m.put("specialty", d.get("specialty").getAsString());
                    m.put("fee", String.format("%.2f EGP", d.get("consultation_fee").getAsDouble()));
                    m.put("room", d.has("room") && !d.get("room").isJsonNull() ? d.get("room").getAsString() : "");
                    doctors.add(m);
                }
            } else {
                error = r.errorMessage();
            }
        } catch (IOException e) {
            error = ApiClient.UNAVAILABLE_MSG;
        } catch (RuntimeException e) {          // bad JSON from the service
            error = "Unexpected response from the Doctor Service.";
        }

        req.setAttribute("loaded", true);
        req.setAttribute("doctors", doctors);
        req.setAttribute("specialties", SPECIALTIES);
        req.setAttribute("selected", specialty);
        req.setAttribute("error", error);
        req.getRequestDispatcher("/index.jsp").forward(req, resp);
    }
}