// network.cpp
// April 27th 2026
// RYAN MILLER (Code Geass)


// includes class definition from network.h
#include "network.h"

// allows input and output to the terminal
#include <iostream>

// allows socket programming
#include <sys/socket.h>
#include <netinet/in.h>
#include <unistd.h>
#include <cstring>

// allows the use of a standard library without writing 'std::'
using namespace std;


// Constructor for the Network class; creates a network object
Network::Network() {
    server_fd = -1;
    client_socket = -1;
    port = 8080;
}


// Starts the game server
void Network::startServer() {

    // Creates the server socket
    server_fd = socket(AF_INET, SOCK_STREAM, 0);

    if (server_fd == -1) {
        cout << "Failed to create socket." << endl;
        return;
    }

    // Allows the server to reuse the port
    int opt = 1;
    setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    // Stores the server address information
    sockaddr_in server_address;
    memset(&server_address, 0, sizeof(server_address));

    server_address.sin_family = AF_INET;
    server_address.sin_addr.s_addr = INADDR_ANY;
    server_address.sin_port = htons(port);

    // Binds the socket to the port
    if (bind(server_fd, (sockaddr*)&server_address, sizeof(server_address)) < 0) {
        cout << "Failed to bind socket." << endl;
        return;
    }

    // Starts listening for a client connection
    if (listen(server_fd, 1) < 0) {
        cout << "Failed to listen for clients." << endl;
        return;
    }

    // Prints a message showing the server has started
    cout << "Game server started on port " << port << "." << endl;
    cout << "Waiting for client connection..." << endl;

    // Accepts one client connection
    client_socket = accept(server_fd, NULL, NULL);

    if (client_socket < 0) {
        cout << "Failed to accept client connection." << endl;
        return;
    }

    cout << "Client connected." << endl;
}


// function that waits for a request from a player/client
string Network::receiveRequest() {

    char buffer[1024];
    memset(buffer, 0, sizeof(buffer));

    // reads the request from the client
    int bytes_received = recv(client_socket, buffer, sizeof(buffer) - 1, 0);

    if (bytes_received <= 0) {
        return "quit";
    }

    // Returns the request string to the server
    return string(buffer);
}


// sends a message back to the client
void Network::sendMessage(string message) {

    // sends the message to the connected client
    send(client_socket, message.c_str(), message.length(), 0);

    // prints the message to the terminal
    cout << "Sending message: " << message << endl;
}


// sends completed game results to the Python platform server
void Network::sendResultsToPython(string session_result) {

    // Prints the result message to simulate sending it
    cout << "Sending session results to Python server: " << session_result << endl;
}


// Stops the server
void Network::stopServer() {

    // Closes the client socket if it is open
    if (client_socket != -1) {
        close(client_socket);
        client_socket = -1;
    }

    // Closes the server socket if it is open
    if (server_fd != -1) {
        close(server_fd);
        server_fd = -1;
    }

    // Prints a message showing the server has stopped
    cout << "Game server stopped." << endl;
}