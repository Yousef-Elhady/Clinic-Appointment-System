package com.medibook.servlet;

import com.google.gson.*;
import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.util.*;

@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        HttpSession session = req.getSession();
        Integer patientId = (Integer) session.getAttribute(LoginServlet.SESSION_PATIENT_ID);

        // one-time messages left by CancelServlet
        req.setAttribute("message", session.getAttribute("flash"));
        req.setAttribute("error", session.getAttribute("flashError"));
        session.removeAttribute("flash");
        session.removeAttribute("flashError");

        List<Map<String, Object>> appointments = new ArrayList<>();
        try {
            ApiClient.Result r = ApiClient.get(
                    AppConfig.get("service.patient.url") + "/api/patients/" + patientId + "/appointments");
            if (r.status != 200) {
                QuoteServlet.fail(req, resp, r.errorMessage());
                return;
            }

            JsonElement root = JsonParser.parseString(r.body);
            JsonArray arr = root.isJsonArray() ? root.getAsJsonArray()
                    : root.getAsJsonObject().getAsJsonArray("appointments");

            Map<Integer, String> doctorNames = new HashMap<>();   // cache
            boolean doctorServiceDown = false;                    

            for (JsonElement el : arr) {
                JsonObject a = el.getAsJsonObject();
                Map<String, Object> m = QuoteServlet.toMap(a);

                String doctorName = "-", slotDate = "-", startTime = "-";

                if (!doctorServiceDown) {
                    try {
                        if (a.has("doctor_id") && !a.get("doctor_id").isJsonNull()) {
                            int did = a.get("doctor_id").getAsInt();
                            String cached = doctorNames.get(did);
                            if (cached == null) {
                                ApiClient.Result dr = ApiClient.get(
                                        AppConfig.get("service.doctor.url") + "/api/doctors/" + did);
                                if (dr.status == 200) {
                                    cached = dr.json().get("name").getAsString();
                                    doctorNames.put(did, cached);
                                }
                            }
                            if (cached != null) doctorName = cached;
                        }
                        if (a.has("slot_id") && !a.get("slot_id").isJsonNull()) {
                            ApiClient.Result sr = ApiClient.get(
                                    AppConfig.get("service.doctor.url") + "/api/slots/" + a.get("slot_id").getAsInt());
                            if (sr.status == 200) {
                                JsonObject s = sr.json();
                                slotDate = s.get("slot_date").getAsString();
                                startTime = s.get("start_time").getAsString();
                            }
                        }
                    } catch (IOException e) {
                        doctorServiceDown = true;         
                    } catch (RuntimeException e) {
                    }
                }

                m.put("doctor_name", doctorName);
                m.put("slot_date", slotDate);
                m.put("start_time", startTime);
                appointments.add(m);
            }
        } catch (IOException e) {
            QuoteServlet.fail(req, resp, ApiClient.UNAVAILABLE_MSG);
            return;
        } catch (RuntimeException e) {
            QuoteServlet.fail(req, resp, "Unexpected response from a backend service.");
            return;
        }

        appointments.sort((x, y) -> Long.compare(idOf(y), idOf(x)));

        req.setAttribute("appointments", appointments);   
        req.getRequestDispatcher("/myappointments.jsp").forward(req, resp);
    }

    private static long idOf(Map<String, Object> m) {
        Object v = m.get("appointment_id");
        return v instanceof Number ? ((Number) v).longValue() : 0L;
    }
}