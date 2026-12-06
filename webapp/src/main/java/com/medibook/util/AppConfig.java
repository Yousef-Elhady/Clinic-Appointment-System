package com.medibook.util;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/** Reads config.properties once. (Member 6 may replace this with the shared version.) */
public final class AppConfig {
    private static final Properties P = new Properties();

    static {
        try (InputStream in = AppConfig.class.getClassLoader().getResourceAsStream("config.properties")) {
            if (in == null) throw new IllegalStateException("config.properties not found");
            P.load(in);
        } catch (IOException e) {
            throw new ExceptionInInitializerError(e);
        }
    }

    private AppConfig() {}

    public static String get(String key) { return P.getProperty(key); }

    public static int teamNumber() { return Integer.parseInt(P.getProperty("team.number")); }

    public static String clinicName() { return "MediBook-" + teamNumber(); }

    public static String patientServiceUrl() { return P.getProperty("service.patient.url"); }
    public static String doctorServiceUrl() { return P.getProperty("service.doctor.url"); }
    public static String billingServiceUrl() { return P.getProperty("service.billing.url"); }
    public static String appointmentServiceUrl() { return P.getProperty("service.appointment.url"); }
    public static String notificationServiceUrl() { return P.getProperty("service.notification.url"); }
}
