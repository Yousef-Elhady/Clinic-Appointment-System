package com.medibook.servlet;

import com.google.gson.*;
import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.util.*;

@WebServlet("/slots")
public class SlotServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        String idParam = req.getParameter("doctor_id");
        String error = null;
        String doctorName = "";
        Map<String, List<Map<String, String>>> grouped = new LinkedHashMap<>();

        int doctorId = -1;
        try {
            doctorId = Integer.parseInt(idParam == null ? "" : idParam.trim());
            if (doctorId <= 0) throw new NumberFormatException();
        } catch (NumberFormatException e) {
            error = "Please choose a valid doctor.";
        }

        if (error == null) {
            String base = AppConfig.get("service.doctor.url") + "/api/doctors/" + doctorId;
            try {
                ApiClient.Result dr = ApiClient.get(base);
                if (dr.status != 200) {
                    error = dr.errorMessage();                  
                } else {
                    doctorName = JsonParser.parseString(dr.body).getAsJsonObject().get("name").getAsString();
                    ApiClient.Result sr = ApiClient.get(base + "/slots");
                    if (sr.status != 200) {
                        error = sr.errorMessage();
                    } else {
                        for (JsonElement el : JsonParser.parseString(sr.body).getAsJsonArray()) {
                            JsonObject s = el.getAsJsonObject();
                            Map<String, String> m = new LinkedHashMap<>();
                            m.put("slot_id", s.get("slot_id").getAsString());
                            m.put("start_time", s.get("start_time").getAsString());
                            grouped.computeIfAbsent(s.get("slot_date").getAsString(), k -> new ArrayList<>()).add(m);
                        }
                    }
                }
            } catch (IOException e) {
                error = ApiClient.UNAVAILABLE_MSG;
            } catch (RuntimeException e) {
                error = "Unexpected response from the Doctor Service.";
            }
        }

        req.setAttribute("doctorId", doctorId);
        req.setAttribute("doctorName", doctorName);
        req.setAttribute("grouped", grouped);
        req.setAttribute("error", error);
        req.getRequestDispatcher("/slots.jsp").forward(req, resp);
    }
}