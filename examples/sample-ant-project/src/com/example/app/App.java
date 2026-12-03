package com.example.app;

import com.acme.Client;
import com.acme.util.Strings;
import org.apache.commons.lang3.StringUtils;

public class App {
    public static void main(String[] args) {
        Client c = new Client();
        System.out.println(Strings.upper("hi"));
        System.out.println(StringUtils.trim("  x  "));
    }
}
