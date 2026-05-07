<<<<<<< HEAD
// network.h
// April 27th 2026
// Ryan Miller (Code Geass)

// used to prevent including the file multiple times during compilation
#ifndef NETWORK_H
#define NETWORK_H

// string library, to include player IDs, Game IDs, and also messagese
#include <string>


// Handles communication between the client, C++ game server, and Python platform server
class Network {

public:

    // Network() is the constructor used to create Network object
=======
#ifndef NETWORK_H
#define NETWORK_H

// allows the use of strings
#include <string>

// Network class used to start the server, receive requests, send messages, and stop the server
class Network {
private:

    // Stores the server socket file descriptor
    int server_fd;

    // Stores the most recently connected client socket
    int client_socket;

public:

    // Constructor for the Network class; creates a network object
>>>>>>> 47dedb6bd6fc392239dd3bd3a687704787affccc
    Network();

    // Starts the game server
    void startServer();

<<<<<<< HEAD
    // Receives a request from a player or client
    std::string receiveRequest();

    // Sends a message back to a player or client
    void sendMessage(std::string message);

    // Sends completed game session results back to the Python platform server
=======
    // function that waits for a request from a player/client
    std::string receiveRequest();

    // sends a message back to the client
    void sendMessage(std::string message);

    // sends completed game results to the Python platform server
>>>>>>> 47dedb6bd6fc392239dd3bd3a687704787affccc
    void sendResultsToPython(std::string session_result);

    // Stops the server
    void stopServer();
};

<<<<<<< HEAD

=======
>>>>>>> 47dedb6bd6fc392239dd3bd3a687704787affccc
#endif